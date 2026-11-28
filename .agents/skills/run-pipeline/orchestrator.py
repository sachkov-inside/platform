#!/usr/bin/env python3
"""Lead tickets through a project's pipeline, one run at a time.

Experimental. The orchestrator reads a ticket's stage, starts one run of the task that
stage calls for (a fresh headless session of the client), runs the task's check and
moves the ticket to the next stage. The tasks live in the project's
docs/agents/pipeline.toml; this program only walks them, on this machine as the runner.

The repository's common Git directory holds run-pipeline/<issue>/state.json,
the attempt journal and session logs across task worktree cleanup.
"""
import argparse
from contextlib import ExitStack
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import time
import tempfile
import uuid

from check_delivery import REPO, host, linked_pr

try:
    import tomllib
except ImportError:
    sys.exit("factory: this program needs Python 3.11 or newer")

SESSION = re.compile(r'"(?:session_id|thread_id|sessionID)"\s*:\s*"([^"]+)"')
BLOCKED = "blocked"
DONE = "done"
# How to start one run in a client, the sign that invokes a skill in it, and how it takes a
# reasoning effort. A pipeline adds or replaces clients in its [agents.<name>] tables.
CLIENTS = {
    "claude": {"command": "claude -p {prompt} --model {model} --output-format stream-json --verbose "
                          "--dangerously-skip-permissions", "skill": "/", "effort": "--effort {effort}"},
    # A delivery pushes to a remote and calls the host CLI, both outside the checkout.
    "codex": {"command": "codex exec --sandbox danger-full-access -m {model} --json {prompt}", "skill": "$",
              "effort": "-c model_reasoning_effort={effort}"},
}
CHOICES = ("agent", "model", "effort")


class FactoryError(Exception):
    pass


class Stopped(BaseException):
    """The owner stopped the run."""


def load_pipeline(project):
    path = project / "docs/agents/pipeline.toml"
    if not path.is_file():
        raise FactoryError(f"No pipeline at {path}")
    data = tomllib.loads(path.read_text())
    tasks = data.get("task", [])
    for task in tasks:
        missing = [key for key in ("name", "when", "run", "check", "then") if not task.get(key)]
        if missing:
            raise FactoryError(f"Task {task.get('name', '?')} lacks: {', '.join(missing)}")
    checks = data.get("checks")
    for task in tasks:
        if "{checks}" in task["check"]:
            if not checks:
                raise FactoryError(f"Task {task['name']} uses {{checks}} and the pipeline sets no `checks`")
            task["check"] = task["check"].replace("{checks}", f"( {checks} )")
    if len({task["name"] for task in tasks}) != len(tasks) or len({task["when"] for task in tasks}) != len(tasks):
        raise FactoryError("Task names and their starting stages must be unique")
    return data, tasks


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)


def worktree_roots(project):
    listing = git(project, "worktree", "list", "--porcelain", "-z")
    return [Path(entry[9:]) for entry in listing.stdout.split("\0") if entry.startswith("worktree ")] or [project]


ISSUE_GRAPH = """
query($number: Int!, $endCursor: String) {
  repository(owner: "sachkov-inside", name: "platform") {
    issue(number: $number) {
      labels(first: 100) { nodes { name } pageInfo { hasNextPage } }
      subIssues(first: 100, after: $endCursor) {
        nodes { subIssues(first: 1) { totalCount } }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""


def issue_number(reference):
    if reference.lower().startswith("https://"):
        reference = re.split(r"[?#]", reference, maxsplit=1)[0].rstrip("/")
    match = re.fullmatch(
        r"(?:#|https://github\.com/sachkov-inside/platform/issues/)?([1-9][0-9]*)", reference,
        re.IGNORECASE,
    )
    if not match:
        raise FactoryError("Use a Platform issue number, #number, or its GitHub issue URL")
    return match[1]


def is_spec(project, number):
    result = subprocess.run(
        ["gh", "api", "graphql", "--paginate", "--slurp", "-f", "query=" + ISSUE_GRAPH,
         "-F", "number=" + number], cwd=project, text=True, capture_output=True, timeout=25,
    )
    if result.returncode:
        raise FactoryError(f"Cannot read GitHub issue #{number}: {result.stderr.strip()}")
    try:
        pages = json.loads(result.stdout)
        if not isinstance(pages, list) or not pages:
            raise ValueError("missing issue pages")
        has_children = False
        for page in pages:
            issue = page["data"]["repository"]["issue"]
            if issue is None:
                raise FactoryError(f"#{number} is not a Platform issue")
            labels = issue["labels"]
            if labels["pageInfo"]["hasNextPage"]:
                listing = subprocess.run(
                    ["gh", "api", "--paginate", "--slurp",
                     f"repos/sachkov-inside/platform/issues/{number}/labels?per_page=100"],
                    cwd=project, text=True, capture_output=True, check=True, timeout=25,
                )
                names = [label["name"] for batch in json.loads(listing.stdout) for label in batch]
            else:
                names = [label["name"] for label in labels["nodes"]]
            if "wayfinder:map" in names:
                raise FactoryError("Choose a ticket or specification from the Wayfinder map")
            counts = [child["subIssues"]["totalCount"] for child in issue["subIssues"]["nodes"]]
            if any(type(count) is not int or count < 0 for count in counts):
                raise ValueError("invalid sub-issue count")
            if any(counts):
                raise FactoryError("Choose one specification from this version")
            has_children |= bool(counts)
    except (KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        raise FactoryError(f"Cannot determine the hierarchy of #{number}: {error}") from error
    return has_children


def records_root(project):
    common = git(project, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common.returncode:
        raise FactoryError("Start from a Platform Git checkout")
    return Path(common.stdout.strip()) / "run-pipeline"


class Ticket:
    """An assigned GitHub issue with records shared across project worktrees."""

    def __init__(self, project, ref, spec=False):
        self.project = project
        self.name = self.ref = ref
        self.folder = records_root(project) / ref
        self.spec = spec or bool(self.state().get("spec"))

    def state(self):
        path = self.folder / "state.json"
        return json.loads(path.read_text()) if path.is_file() else {}

    def update(self, **changes):
        """Only the process that leads the ticket writes its state; a whole file replaces the old one."""
        state = self.state() | {"ref": self.ref} | changes
        self.folder.mkdir(parents=True, exist_ok=True)
        fresh = self.folder / "state.json.new"
        fresh.write_text(json.dumps(state, indent=2) + "\n")
        os.replace(fresh, self.folder / "state.json")
        return state

    def lock(self):
        """Hold the ticket for this process. The lock dies with the process, so it never goes stale."""
        self.folder.mkdir(parents=True, exist_ok=True)
        held = (self.folder / "lock").open("w")
        try:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            held.close()
            return None
        return held

    def running(self):
        held = self.lock()
        if held:
            held.close()
        return held is None

    def stage(self):
        return self.state().get("stage")

    def set_stage(self, value, note=None):
        self.update(stage=value, note=note)

    def journal(self, **record):
        self.folder.mkdir(parents=True, exist_ok=True)
        with (self.folder / "runs.jsonl").open("a") as out:
            out.write(json.dumps(dict(ticket=self.name) | record) + "\n")


def agent_argv(pipeline, agent, model, prompt, effort=None):
    custom = os.environ.get("FACTORY_AGENT")
    if custom:  # tests and other launchers: the prompt arrives as the last argument
        return [*shlex.split(custom), prompt]
    client = CLIENTS.get(agent, {}) | pipeline.get("agents", {}).get(agent, {})
    if not client.get("command"):
        raise FactoryError(f"Unknown agent: {agent}. Add [agents.{agent}] with a command to the pipeline")
    if not model:
        raise FactoryError(f"No model for {agent}: name one in the task, at the top of the pipeline or at the start")
    if prompt.startswith("/"):
        prompt = client.get("skill", "/") + prompt[1:]  # the same skill command in this client's spelling
    parts = shlex.split(client["command"])
    if effort:
        if not client.get("effort"):
            raise FactoryError(f"{agent} takes no effort: add `effort` to [agents.{agent}] or drop it for this task")
        at = len(parts) - 1 if parts[-1] == "{prompt}" else len(parts)  # options stay ahead of a trailing prompt
        parts[at:at] = [part.replace("{effort}", effort) for part in shlex.split(client["effort"])]
    return [prompt if part == "{prompt}" else part.replace("{model}", model) for part in parts]


def chosen(pipeline, task, ticket, key):
    """What runs a task: the owner's word at the start, else the task's own line, else the pipeline's."""
    said = ticket.state().get("choices", {}).get(key, {})
    return said.get(task["name"]) or said.get("*") or task.get(key) or pipeline.get(key)


def place(pipeline, ticket):
    """A Platform run belongs to one assigned branch in a linked task worktree."""
    state = ticket.state()
    work = Path(state.get("worktree", ticket.project) or ticket.project)
    if work not in worktree_roots(ticket.project)[1:]:
        raise FactoryError("Start from the assigned Platform task branch in a linked worktree")
    branch = git(work, "branch", "--show-current").stdout.strip()
    if not branch or branch == pipeline["base"] or branch != state.get("branch", branch):
        raise FactoryError("Restore the assigned task branch before continuing")
    if not re.fullmatch(r"[^/]+/" + ticket.ref + r"-.+", branch):
        raise FactoryError(f"Use the assigned <type>/{ticket.ref}-<slug> branch")
    return work, branch


def start_run(argv, work, env, log, timeout, locks, stop_request):
    """The external supervisor retains both leases until the worker tree is gone."""
    supervisor = Path(__file__).resolve().parents[3] / "scripts/owned-process.py"
    read_fd, write_fd = os.pipe()
    with os.fdopen(read_fd, "rb") as control, os.fdopen(write_fd, "wb") as owner, \
            log.open("w") as out, log.with_suffix(".stderr").open("w") as err:
        command = [sys.executable, str(supervisor), json.dumps(argv), str(os.getpid()), str(read_fd)]
        child = subprocess.Popen(command, cwd=work, env=env | {"PWD": str(work)},
                                 stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                 pass_fds=(control.fileno(), *locks), start_new_session=True)
        deadline = time.monotonic() + timeout
        try:
            while child.poll() is None:
                if stop_request.exists():
                    raise Stopped()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return 124
                try:
                    child.wait(timeout=min(0.2, remaining))
                except subprocess.TimeoutExpired:
                    continue
            return child.returncode
        finally:
            owner.close()
            child.wait()


def run_task(pipeline, tasks, ticket, timeout, locks, stop_request):
    """Run the task the ticket's stage calls for. Return the new stage, or None when no task applies."""
    task = next((item for item in tasks if item["when"] == ticket.stage()), None)
    if task is None:
        if ticket.stage() not in (BLOCKED, DONE, "cancelled", "needs-owner"):
            raise FactoryError(f"Unknown saved stage: {ticket.stage()}")
        return None
    work, branch = place(pipeline, ticket)
    state = ticket.state()
    if task["name"] in ("verify", "deliver") and not Path(state.get("implementation_report") or "").is_file():
        # Old runs only had shared notes. Collect a fresh review before trusting that handoff.
        ticket.set_stage("ready")
        return "ready"
    if task.get("reverify") and (
        not Path(state.get("verification_report") or "").is_file()
        or state.get("verified_head") != git(work, "rev-parse", "HEAD").stdout.strip()
    ):
        ticket.set_stage(task["reverify"])
        return task["reverify"]
    ref = ticket.ref
    env = os.environ | {"FACTORY_TICKET": ref, "FACTORY_TICKET_NAME": ticket.name, "FACTORY_TASK": task["name"]}
    agent = chosen(pipeline, task, ticket, "agent") or "claude"
    model, effort = chosen(pipeline, task, ticket, "model"), chosen(pipeline, task, ticket, "effort")
    instruction = task.get("run_spec", task["run"]) if ticket.spec else task["run"]
    prompt = instruction.format(ticket=ref, name=ticket.name) + (
        "\nStay within the agreed ticket. Record unrelated findings and remaining limitations in "
        "$FACTORY_HANDOFF. If an unrelated defect blocks a required check, write its cause to "
        "$FACTORY_BLOCKER and stop before fixing it. Read existing handoff notes on entry. "
        "Carry every unresolved limitation and approved scope change into the PR and owner summary."
    )
    env["FACTORY_HANDOFF"] = str(ticket.folder / "handoff.md")
    env["FACTORY_VERIFIED_HEAD"] = state.get("verified_head") or ""
    env["FACTORY_VERIFICATION_REPORT"] = state.get("verification_report") or ""
    env["FACTORY_IMPLEMENTATION_HEAD"] = state.get("implementation_head") or ""
    env["FACTORY_PREVIOUS_RESULT"] = state.get("implementation_report") or ""
    env["FACTORY_PR"] = str(state.get("pr", {}).get("number", ""))
    prompt += " Keep the assigned branch unchanged throughout this ticket."
    if task.get("verification"):
        ticket.update(verified_head=None, verification_report=None)
        prompt += " Write this attempt's new verification report to $FACTORY_REPORT with the full commit SHA."
    argv = agent_argv(pipeline, agent, model, prompt, effort)
    reason = "the task's check did not pass"
    limit = int(task.get("timeout", timeout))
    if git(work, "status", "--porcelain").stdout.strip():
        raise FactoryError("Restore a clean assigned worktree before starting a stage")
    for _ in range(int(task.get("attempts", 1))):
        attempt = len(list(ticket.folder.glob(f"{task['name']}-*.jsonl"))) + 1  # counted across starts; each keeps its log
        attempt_dir = Path(tempfile.mkdtemp(prefix=f"{task['name']}-{attempt}-", dir=ticket.folder))
        env["FACTORY_DELIVERY"] = str(attempt_dir / "delivery.json")
        env["FACTORY_BLOCKER"] = str(attempt_dir / "blocker.txt")
        env["FACTORY_REPORT"] = str(attempt_dir / "report.md")
        start_head = git(work, "rev-parse", "HEAD").stdout.strip()
        log = ticket.folder / f"{task['name']}-{attempt}.jsonl"
        running = dict(task=task["name"], attempt=attempt, started=int(time.time()), log=log.name)
        ticket.update(running=running)
        started = time.monotonic()
        try:
            code = start_run(argv, work, env, log, limit, locks, stop_request)
            ticket.update(running=running | {"checking": True})
            blocker = attempt_dir / "blocker.txt"
            if blocker.is_file():
                check = subprocess.CompletedProcess([], 3, blocker.read_text(), "")
            elif git(work, "branch", "--show-current").stdout.strip() != branch:
                check = subprocess.CompletedProcess([], 3, f"worker changed the assigned branch {branch}", "")
            elif code:
                check = subprocess.CompletedProcess([], 1, f"agent exited {code}", "")
            elif git(work, "status", "--porcelain").stdout.strip():
                check = subprocess.CompletedProcess([], 3, "The worker left uncommitted changes", "")
            elif task.get("verification") and git(work, "rev-parse", "HEAD").stdout.strip() != start_head:
                check = subprocess.CompletedProcess([], 1, "HEAD changed during verification", "")
            else:
                remaining = max(0, limit - (time.monotonic() - started))
                check_log = attempt_dir / "check.out"
                exit_code = start_run(["/bin/sh", "-c", task["check"]], work, env, check_log, remaining, locks, stop_request)
                check = subprocess.CompletedProcess([], exit_code, check_log.read_text(errors="replace"),
                                                    check_log.with_suffix(".stderr").read_text(errors="replace"))
        except Stopped:
            ticket.journal(task=task["name"], attempt=attempt, stopped=True, session=session_id(log), log=log.name)
            raise
        finally:
            ticket.update(running=None)
        output = (check.stdout + check.stderr).strip()
        passed = check.returncode == 0
        if not passed:
            log.with_suffix(".check.log").write_text(output + "\n")
            reason = (output.splitlines() or ["the task's check did not pass"])[-1]
            if code == 124:
                reason = f"the run hit its limit of {limit // 60} min; then: {reason}"
        ticket.journal(task=task["name"], attempt=attempt, agent=agent, model=model, effort=effort, agent_exit=code,
                     check_exit=check.returncode, seconds=round(time.monotonic() - started, 1),
                     session=session_id(log), log=log.name, artifacts=attempt_dir.name, **({} if passed else {"reason": reason}))
        if (not passed and not blocker.is_file() and code == 0 and check.returncode != 3
                and task.get("reverify") and git(work, "rev-parse", "HEAD").stdout.strip() != start_head
                and not ticket.state().get("delivery_recheck")):
            ticket.update(delivery_recheck=True)
            ticket.set_stage(task["reverify"])
            return task["reverify"]
        if passed:
            if task.get("reverify"):
                ticket.update(delivery_recheck=False)
            changes = {}
            if task.get("verification"):
                changes.update(verified_head=start_head, verification_report=env["FACTORY_REPORT"])
            elif task["name"] in ("implement", "rework"):
                changes.update(implementation_report=env["FACTORY_REPORT"],
                               implementation_head=git(work, "rev-parse", "HEAD").stdout.strip())
            elif task["name"] == "deliver":
                changes["pr"] = json.loads(Path(env["FACTORY_DELIVERY"]).read_text())
            ticket.update(stage=task["then"], blocked_at=None, note=None, **changes)
            return task["then"]
        if check.returncode == 3:  # the check says a retry cannot help
            break
    ticket.update(blocked_at=task["when"])
    ticket.set_stage(BLOCKED, f"Blocked at {task['name']}: {reason}")
    return BLOCKED


def session_id(log):
    found = SESSION.search(log.read_text(errors="replace")) if log.is_file() else None
    return found[1] if found else None


def lead(pipeline, tasks, ticket, args):
    held = ticket.lock()
    if held is None:
        raise FactoryError(f"{ticket.name} is already running")
    with ExitStack() as stack:
        stack.enter_context(held)
        run_id = uuid.uuid4().hex
        stop_request = ticket.folder / ("stop-" + run_id)
        ticket.update(run_id=run_id, pid=os.getpid(), running=None, last_exit=None, note=None)
        exit_code = 1
        try:
            current = ticket.stage()
            if args.stage and not (args.stage == "rework" and current == "needs-owner"):
                raise FactoryError("Rework starts from a draft waiting for the owner")
            if current == "needs-owner" and not ticket.state().get("pr"):
                legacy = ticket.state()
                pr = linked_pr(legacy["branch"], ticket.ref, legacy["branch"], ticket.project)
                if pr["headRefOid"] != legacy.get("verified_head"):
                    raise FactoryError("The legacy PR no longer matches the verified commit")
                ticket.update(pr={"number": pr["number"], "url": pr["url"]})
            if current in (DONE, "cancelled", "needs-owner") and not args.stage:
                if current == "needs-owner" and not ticket.state().get("implementation_report"):
                    raise FactoryError("Legacy delivery has shared notes only; use --stage rework for fresh reports, "
                                       "or finish after its verified PR merges")
                exit_code = 0
                return exit_code
            work, _ = place(pipeline, ticket)
            gitdir = Path(git(work, "rev-parse", "--absolute-git-dir").stdout.strip())
            lease = stack.enter_context((gitdir / "run-pipeline.lock").open("a"))
            try:
                fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise FactoryError("Another pipeline owns this worktree") from None
            work, branch = place(pipeline, ticket)
            if not ticket.state().get("worktree"):
                ticket.update(worktree=str(work), branch=branch, ready=True)
            if "spec" not in ticket.state():
                detected = is_spec(work, ticket.ref)
                if args.spec and not detected:
                    raise FactoryError("--spec requires a specification with child tickets")
                ticket.update(spec=detected)
            ticket.spec = ticket.state()["spec"]
            said = ticket.state().get("choices", {})
            for key in CHOICES:
                for word in getattr(args, key):
                    name, _, value = word.rpartition("=")
                    if name and name not in {item["name"] for item in tasks}:
                        raise FactoryError(f"No task named {name} in the pipeline")
                    said.setdefault(key, {})[name or "*"] = value
            ticket.update(choices=said)
            if args.stage:
                ticket.set_stage(args.stage)
            elif current == BLOCKED:
                ticket.set_stage(ticket.state()["blocked_at"])
            elif current is None:
                ticket.set_stage("ready")
            while not stop_request.exists():
                result = run_task(pipeline, tasks, ticket, args.timeout,
                                  (held.fileno(), lease.fileno()), stop_request)
                if result is None:
                    exit_code = 2 if ticket.stage() == BLOCKED else 0
                    return exit_code
                print(f"{ticket.ref}: {result}", flush=True)
            raise Stopped()
        except Stopped:
            exit_code = 130
            ticket.update(note="Run stopped before completion")
            raise
        except (FactoryError, OSError, ValueError, subprocess.SubprocessError) as error:
            ticket.update(note=str(error))
            raise
        finally:
            ticket.update(pid=None, running=None, run_id=None, last_exit=exit_code)
            stop_request.unlink(missing_ok=True)


def finish(ticket, deferred=None, cancel=False):
    """The ticket's work is merged or dropped and cleared: stop leading it."""
    held = ticket.lock()
    if held is None:
        raise FactoryError(f"{ticket.name} is still running")
    try:
        state = ticket.state()
        if not state:
            raise FactoryError(f"No recorded run for {ticket.ref}")
        work, branch = state.get("worktree"), state.get("branch")
        final_stage = "cancelled" if cancel else DONE
        if state.get("outcome") and state["outcome"] != final_stage:
            raise FactoryError("This run already has a different confirmed outcome")
        if state.get("outcome") != final_stage:
            if cancel:
                issue = host("issue view", ticket.ref, "--json", "state,stateReason", cwd=ticket.project)
                if (issue["state"], issue["stateReason"]) != ("CLOSED", "NOT_PLANNED"):
                    raise FactoryError("Cancellation requires a GitHub issue closed as not planned")
                saved_pr = state.get("pr")
                if saved_pr:
                    recorded = host("pr view", str(saved_pr["number"]), "--json", "state", cwd=ticket.project)
                    if recorded["state"] != "CLOSED":
                        raise FactoryError("Cancellation requires the recorded PR to be closed without merging")
                elif branch and host("pr list", "--head", branch, "--state", "merged", "--limit", "1",
                                     "--json", "number", cwd=ticket.project):
                    raise FactoryError("The task branch already has a merged PR")
                if branch and host("pr list", "--head", branch, "--state", "open", "--json", "number",
                                   cwd=ticket.project):
                    raise FactoryError("Close the task PR before finishing cancellation")
            else:
                if state.get("stage") not in ("needs-owner", DONE):
                    raise FactoryError("Only a verified delivery can finish as merged")
                ref = state.get("pr", {}).get("number") or branch
                if not ref:
                    # A completed legacy run may have cleared both branch and worktree.
                    head = state.get("verified_head", "")
                    if not re.fullmatch(r"[0-9a-f]{40}", head):
                        raise FactoryError("No verified Git commit in the legacy record")
                    rows = json.loads(subprocess.check_output(
                        ["gh", "api", "--paginate", "--slurp", f"repos/{REPO}/commits/{head}/pulls"],
                        cwd=ticket.project, text=True, timeout=30))
                    candidates = [row for page in rows for row in page if row["merged_at"] and
                                  row["head"]["sha"] == head and re.fullmatch(
                                      r"[^/]+/" + ticket.ref + r"-.+", row["head"]["ref"])]
                    if len(candidates) != 1:
                        raise FactoryError("Could not identify one merged PR for the legacy commit")
                    ref = candidates[0]["number"]
                    branch = candidates[0]["head"]["ref"]
                pr = linked_pr(ref, ticket.ref, branch, ticket.project)
                if pr["state"] != "MERGED" or pr["headRefOid"] != state.get("verified_head"):
                    raise FactoryError("The verified PR head has not been merged")
                ticket.update(pr={"number": pr["number"], "url": pr["url"]})
        remains = (work and Path(work).exists()) or (
            branch and git(ticket.project, "show-ref", "--verify", "--quiet", "refs/heads/" + branch).returncode == 0)
        reason = (deferred or state.get("cleanup_pending") or "worktree or local branch remains") if remains else deferred
        ticket.update(stage=final_stage, outcome=final_stage, worktree=work if reason else None,
                      branch=branch if reason else None, cleanup_pending=reason, blocked_at=None, note=None, last_exit=0,
                      pid=None, run_id=None, running=None)
    finally:
        held.close()


def tickets_in(project):
    return [Ticket(project, state.parent.name) for state in sorted(records_root(project).glob("*/state.json"))
            if state.parent.name.isdecimal()]


def event(entry):
    """One journal entry in words: what ran and how it ended."""
    name = f"{entry['task']} attempt {entry['attempt']}"
    if entry.get("stopped"):
        return f"{name} stopped"
    if entry.get("check_exit") == 0:
        return f"{name} passed"
    where = f" (check output in {Path(entry['log']).with_suffix('.check.log')})" if entry.get("log") else ""
    return f"{name} failed: {entry.get('reason', 'the check did not pass')}{where}"


def report(ticket):
    """Print the journal entries no wait has reported yet. Return whether there were any."""
    journal, seen = ticket.folder / "runs.jsonl", ticket.folder / "reported"
    entries = [json.loads(line) for line in journal.read_text().splitlines() if line.strip()] if journal.is_file() else []
    done = int(seen.read_text() or 0) if seen.is_file() else 0
    for entry in entries[done:]:
        print(event(entry), flush=True)
    if len(entries) > done:
        seen.write_text(str(len(entries)))
    return len(entries) > done


def status_line(ticket):
    state = ticket.state()
    active = ticket.running()
    running = state.get("running") if active else None
    journal = ticket.folder / "runs.jsonl"
    last = json.loads(journal.read_text().splitlines()[-1]) if journal.is_file() and journal.read_text().strip() else {}
    parts = [ticket.name, ticket.stage() or "-"]
    if running:
        minutes = (int(time.time()) - running["started"]) // 60
        doing = "checking" if running.get("checking") else "running"
        parts.append(f"{doing} {running['task']} attempt {running['attempt']} for {minutes} min")
        current = session_id(ticket.folder / running.get("log", ""))
        if current:
            parts.append(f"session {current}")
    else:
        parts.append("running" if active else "not running")
    if last and not running:
        parts.append(f"last: {event(last)}")
        if last.get("session"):
            parts.append(f"session {last['session']}")
    if state.get("worktree"):
        parts.append(f"in {state['worktree']} on {state.get('branch')}")
    if not active and state.get("run_id"):
        parts.append("interrupted before recording exit")
    if state.get("note"):
        parts.append(state["note"])
    if state.get("pr"):
        parts.append(state["pr"]["url"])
    if state.get("cleanup_pending"):
        parts.append(f"cleanup pending: {state['cleanup_pending']}")
    parts.append(f"records: {ticket.folder}")
    return "\t".join(parts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    parser.add_argument("command", choices=("run", "status", "stop", "wait", "finish"))
    parser.add_argument("ticket", nargs="?", help="GitHub issue number or URL; omit for a status listing")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--stage", choices=("rework",), help="run: start the named ticket from this stage, such as rework")
    parser.add_argument("--spec", action="store_true", help="run: the tracker reference is a spec with tickets")
    for key in CHOICES:
        parser.add_argument(f"--{key}", action="append", default=[], metavar="[TASK=]VALUE",
                            help=f"run: the {key} for this ticket's runs, for every task or for the named one")
    parser.add_argument("--detach", action="store_true", help="run: return at once and leave the run in the background")
    parser.add_argument("--timeout", type=int, default=5400, help="seconds for one run")
    parser.add_argument("--defer-cleanup", metavar="REASON", help="finish: why cleanup must wait")
    parser.add_argument("--cancel", action="store_true", help="finish an explicitly cancelled issue")
    args = parser.parse_args(argv)
    try:
        project = args.project.resolve()
        pipeline, tasks = load_pipeline(project)
        if args.ticket is not None:
            args.ticket = issue_number(args.ticket)
        if args.command == "run" and args.ticket is None:
            raise FactoryError("Name the assigned GitHub issue")
        ticket = Ticket(project, args.ticket, args.spec) if args.ticket else None
        if args.command not in ("run", "status") and ticket is None:
            raise FactoryError(f"{args.command} needs a ticket")
        if args.command == "status":
            for item in [ticket] if ticket else tickets_in(project):
                print(status_line(item))
            return 0
        if args.command == "stop":
            if not ticket.running():
                print(f"{ticket.name} is not running")
                return 0
            run_id = ticket.state().get("run_id")
            if not run_id:
                raise FactoryError("Run ownership is changing; check status and retry stop")
            (ticket.folder / ("stop-" + run_id)).touch()
            for _ in range(150):
                if not ticket.running():
                    break
                if ticket.state().get("run_id") not in (run_id, None):
                    break
                time.sleep(0.2)
            else:
                raise FactoryError("Stop requested; the run has not confirmed exit")
            print(f"Stopped {ticket.name}; run it again to continue from {ticket.stage()}")
            return 0
        if args.command == "finish":
            finish(ticket, args.defer_cleanup, args.cancel)
            print(status_line(ticket))
            return 0
        if args.command == "wait":
            while not report(ticket) and ticket.running():  # return at each finished attempt and at the end
                time.sleep(2)
            report(ticket)
            print(status_line(ticket))
            if ticket.running():
                return 0
            state = ticket.state()
            if state.get("run_id"):
                return 130
            return state.get("last_exit") or (2 if ticket.stage() == BLOCKED else 0)
        if args.detach:
            if ticket and ticket.running():
                raise FactoryError(f"{ticket.name} is already running")
            again = [sys.executable, str(Path(__file__).resolve()), *[arg for arg in (argv or sys.argv[1:]) if arg != "--detach"]]
            folder = ticket.folder
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / "run.log").open("a") as out:
                child = subprocess.Popen(again, cwd=Path.cwd(), stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                                         start_new_session=True)
            while child.poll() is None and ticket.state().get("pid") != child.pid:
                time.sleep(0.05)  # return once the run holds the ticket, so a wait that follows sees it
            if child.poll() not in (None, 0):
                raise FactoryError(f"The run did not start; see {folder / 'run.log'}")
            print(f"Started in the background (pid {child.pid}); follow it with status")
            return 0

        def stop(*_):
            raise Stopped()
        for sign in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sign, stop)
        return lead(pipeline, tasks, ticket, args)
    except Stopped:
        print("factory: stopped", file=sys.stderr)
        return 130
    except (FactoryError, ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"factory: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
