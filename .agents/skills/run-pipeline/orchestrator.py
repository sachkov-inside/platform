#!/usr/bin/env python3
"""Lead tickets through a project's pipeline, one run at a time.

Experimental. The orchestrator reads a ticket's stage, starts one run of the task that
stage calls for (a fresh headless session of the client), runs the task's check and
moves the ticket to the next stage. The tasks live in the project's
docs/agents/pipeline.toml; this program only walks them, on this machine as the runner.

State is the ticket's stage (a line in a ticket file, else state.json) and one folder per
ticket under .factory/: state.json, the journal of runs and each run's log. An
orchestrator that dies or is stopped loses nothing: the next one starts from the
recorded stage.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import tempfile
try:
    import tomllib
except ImportError:
    sys.exit("factory: this program needs Python 3.11 or newer")

STAGE = re.compile(r"^\*\*Stage:\*\* *(\S+) *$", re.M)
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


class Ticket:
    """A ticket or spec file of the local tracker, or a reference the host tracker understands."""

    def __init__(self, project, ref, spec=False):
        path = project / ref
        self.project = project
        self.file = path if not ref.isdecimal() and path.is_file() else None
        self.ref = str(path.relative_to(project)) if self.file else ref
        if not self.file:
            self.name = re.sub(r"[^A-Za-z0-9._-]+", "-", ref).strip("-")
        elif path.name == "spec.md":  # a spec is named by its feature folder
            self.name = path.parent.name
        elif path.parent.name == "issues":  # ticket numbers restart in every feature
            self.name = f"{path.parent.parent.name}-{path.stem}"
        else:
            self.name = path.stem
        if not self.name:
            raise FactoryError(f"Cannot name the ticket: {ref}")
        self.folder = project / ".factory" / self.name
        roots = worktree_roots(project)
        self.durable_folder = roots[0] / ".factory" / self.name
        if self.file and ((self.durable_folder / "state.json").is_file() or not (self.folder / "state.json").exists()):
            self.folder = self.durable_folder
        if not self.file:
            for record in self.durable_folder.parent.glob("*/state.json"):
                if json.loads(record.read_text()).get("ref") == self.ref:
                    self.name = record.parent.name
                    self.durable_folder = record.parent
                    break
            self.folder = self.durable_folder
            if not (self.folder / "state.json").exists():
                legacy = [root / ".factory" / self.name for root in roots[1:]
                          if (root / ".factory" / self.name / "state.json").is_file()]
                if len(legacy) > 1:
                    raise FactoryError(f"Multiple legacy runs for {ref}: {legacy}")
                if legacy:
                    self.folder = legacy[0]
        known = self.state().get("ref", self.ref)
        if known != self.ref:
            raise FactoryError(f"{self.ref} and {known} share the name {self.name}; rename one of them")
        self.spec = spec or bool(self.file and path.name == "spec.md") or bool(self.state().get("spec"))

    def preserve_legacy_run(self):
        """Publish an intact snapshot before the linked checkout can be cleaned."""
        if self.folder == self.durable_folder:
            return
        parent = self.durable_folder.parent
        parent.mkdir(exist_ok=True)
        if self.durable_folder.exists():
            raise FactoryError(f"An existing run occupies {self.durable_folder}")
        with tempfile.TemporaryDirectory(dir=parent) as temporary:
            snapshot = Path(temporary) / self.name
            shutil.copytree(self.folder, snapshot, symlinks=True)
            evidence = self.folder.parent.parent / ".evidence/report.md"
            if evidence.is_file():
                shutil.copyfile(evidence, snapshot / "legacy-verification.md")
            state_path = snapshot / "state.json"
            state = json.loads(state_path.read_text())
            state["stage"] = self.stage()
            if state.get("verification_report"):
                old = Path(state["verification_report"])
                if old.is_relative_to(self.folder):
                    state["verification_report"] = str(self.durable_folder / old.relative_to(self.folder))
            state_path.write_text(json.dumps(state, indent=2) + "\n")
            ignore = parent / ".gitignore"
            if not ignore.exists():
                ignore.write_text("*\n")
            snapshot.rename(self.durable_folder)
        self.folder = self.durable_folder

    def state(self):
        path = self.folder / "state.json"
        return json.loads(path.read_text()) if path.is_file() else {}

    def update(self, **changes):
        """Only the process that leads the ticket writes its state; a whole file replaces the old one."""
        state = self.state() | {"ref": self.ref} | changes
        self.folder.mkdir(parents=True, exist_ok=True)
        ignore = self.folder.parent / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n")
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
        if self.file:
            found = STAGE.search(self.file.read_text())
            return found[1] if found else None
        return self.state().get("stage")

    def set_stage(self, value, note=None):
        if not self.file:
            self.update(stage=value, note=note)
            return
        text = self.file.read_text()
        line = f"**Stage:** {value}"
        text = STAGE.sub(line, text, count=1) if STAGE.search(text) else text.rstrip("\n") + f"\n\n{line}\n"
        if note:
            text = text.rstrip("\n") + f"\n\n> {note}\n"
        self.file.write_text(text)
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
    if not state.get("worktree"):
        ticket.update(worktree=str(work), branch=branch, spec=ticket.spec, ready=True)
    return work


def start_run(argv, work, env, log, timeout):
    """Start one run in its own process group and wait for it, so a stop ends everything it started."""
    with log.open("w") as out, log.with_suffix(".stderr").open("w") as err:
        # Some clients take their folder from PWD rather than from the process.
        child = subprocess.Popen(argv, cwd=work, env=env | {"PWD": str(work)}, stdin=subprocess.DEVNULL, stdout=out,
                                 stderr=err, start_new_session=True)
        try:
            return child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return 124
        finally:  # a timeout, a stop or a crash here: nothing the run started outlives it
            for sign in (signal.SIGTERM, signal.SIGKILL):
                if child.poll() is not None:
                    break
                try:
                    os.killpg(child.pid, sign)
                    child.wait(timeout=10)
                except (ProcessLookupError, subprocess.TimeoutExpired):
                    pass


def run_task(pipeline, tasks, ticket, timeout):
    """Run the task the ticket's stage calls for. Return the new stage, or None when no task applies."""
    task = next((item for item in tasks if item["when"] == ticket.stage()), None)
    if task is None:
        return None
    work = place(pipeline, ticket)
    branch = ticket.state().get("branch")
    # A run reads the ticket where it works; a ticket file git does not carry stays in the project.
    ref = ticket.ref if not ticket.file or (work / ticket.ref).is_file() else str(ticket.file)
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
    env["FACTORY_VERIFIED_HEAD"] = ticket.state().get("verified_head") or ""
    prompt += " Keep the assigned branch unchanged throughout this ticket."
    if task.get("verification"):
        ticket.update(verified_head=None, verification_report=None)
        prompt += " Write this attempt's new verification report to $FACTORY_REPORT with the full commit SHA."
    argv = agent_argv(pipeline, agent, model, prompt, effort)
    reason = "the task's check did not pass"
    limit = int(task.get("timeout", timeout))
    for _ in range(int(task.get("attempts", 1))):
        attempt = len(list(ticket.folder.glob(f"{task['name']}-*.jsonl"))) + 1  # counted across starts; each keeps its log
        attempt_dir = Path(tempfile.mkdtemp(prefix=f"{task['name']}-{attempt}-", dir=ticket.folder))
        env["FACTORY_BLOCKER"] = str(attempt_dir / "blocker.txt")
        env["FACTORY_REPORT"] = str(attempt_dir / "report.md")
        start_head = git(work, "rev-parse", "HEAD").stdout.strip()
        log = ticket.folder / f"{task['name']}-{attempt}.jsonl"
        running = dict(task=task["name"], attempt=attempt, started=int(time.time()), log=log.name)
        ticket.update(running=running)
        started = time.monotonic()
        try:
            try:
                code = start_run(argv, work, env, log, limit)
            except Stopped:
                ticket.journal(task=task["name"], attempt=attempt, stopped=True, session=session_id(log), log=log.name)
                raise
            ticket.update(running=running | {"checking": True})
            blocker = attempt_dir / "blocker.txt"
            if blocker.is_file():
                check = subprocess.CompletedProcess([], 3, blocker.read_text(), "")
            elif git(work, "branch", "--show-current").stdout.strip() != branch:
                check = subprocess.CompletedProcess([], 3, f"worker changed the assigned branch {branch}", "")
            elif code:
                check = subprocess.CompletedProcess([], 1, f"agent exited {code}", "")
            elif task.get("verification") and git(work, "rev-parse", "HEAD").stdout.strip() != start_head:
                check = subprocess.CompletedProcess([], 1, "HEAD changed during verification", "")
            else:
                check = subprocess.run(task["check"], shell=True, cwd=work, env=env, capture_output=True, text=True)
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
            if task.get("verification"):
                ticket.update(verified_head=start_head, verification_report=env["FACTORY_REPORT"])
            ticket.update(blocked_at=None)
            ticket.set_stage(task["then"])
            return task["then"]
        if check.returncode == 3:  # the check says a retry cannot help
            break
    ticket.update(blocked_at=task["when"])
    ticket.set_stage(BLOCKED, f"Blocked at {task['name']}: {reason}")
    return BLOCKED


def session_id(log):
    found = SESSION.search(log.read_text(errors="replace")) if log.is_file() else None
    return found[1] if found else None


def lead(pipeline, tasks, ticket, timeout, prepare_stage=None):
    """Advance one ticket until it reaches a stage no task starts from. Return whether it moved."""
    held = ticket.lock()
    if held is None:
        raise FactoryError(f"{ticket.name} is already running")
    moved = False
    try:
        ticket.update(pid=os.getpid())
        if prepare_stage:
            prepare_stage()
        while True:
            result = run_task(pipeline, tasks, ticket, timeout)
            if result is None:
                return moved
            print(f"{ticket.ref}: {result}", flush=True)
            moved = True
    finally:
        ticket.update(pid=None)
        held.close()


def finish(ticket, deferred=None):
    """The ticket's work is merged or dropped and cleared: stop leading it."""
    held = ticket.lock()
    if held is None:
        raise FactoryError(f"{ticket.name} is still running")
    try:
        state = ticket.state()
        if not state:
            raise FactoryError(f"No recorded run for {ticket.ref}")
        work, branch = state.get("worktree"), state.get("branch")
        remains = (work and Path(work).exists()) or (
            branch and git(ticket.project, "show-ref", "--verify", "--quiet", "refs/heads/" + branch).returncode == 0)
        reason = (deferred or state.get("cleanup_pending") or "worktree or local branch remains") if remains else deferred
        ticket.update(worktree=work if reason else None, branch=branch if reason else None,
                      cleanup_pending=reason, blocked_at=None)
        ticket.set_stage(DONE)
        ticket.preserve_legacy_run()
    finally:
        held.close()


def tickets_in(project, pattern):
    found = set(project.glob(pattern)) | set(project.glob(".scratch/*/issues/*.md"))
    files = {path for path in found if path.is_file() and STAGE.search(path.read_text())}
    tickets = {ticket.name: ticket for ticket in (Ticket(project, str(path.relative_to(project))) for path in sorted(files))}
    states = set(project.glob(".factory/*/state.json")) | {path for root in worktree_roots(project) for path in (root / ".factory").glob("*/state.json")}
    for state in sorted(states):  # saved tickets may outlive the checkout holding their file
        saved = json.loads(state.read_text())
        if state.parent.name not in tickets and "stage" in saved:
            tickets[state.parent.name] = Ticket(project, saved.get("ref", state.parent.name))
    return list(tickets.values())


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
    running = state.get("running") if ticket.running() else None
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
        parts.append("not running")
    if last and not running:
        parts.append(f"last: {event(last)}")
        if last.get("session"):
            parts.append(f"session {last['session']}")
    if state.get("worktree"):
        parts.append(f"in {state['worktree']} on {state.get('branch')}")
    if state.get("cleanup_pending"):
        parts.append(f"cleanup pending: {state['cleanup_pending']}")
    parts.append(f"records: {ticket.folder}")
    return "\t".join(parts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    parser.add_argument("command", choices=("run", "status", "stop", "wait", "finish", "preserve"))
    parser.add_argument("ticket", nargs="?", help="ticket or spec file relative to the project, or a tracker reference; "
                                                "run and status take every staged ticket without it")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--tickets", default=".scratch/*/*.md", help="glob of local ticket files that may carry a stage")
    parser.add_argument("--stage", help="run: start the named ticket from this stage, such as rework")
    parser.add_argument("--spec", action="store_true", help="run: the tracker reference is a spec with tickets")
    for key in CHOICES:
        parser.add_argument(f"--{key}", action="append", default=[], metavar="[TASK=]VALUE",
                            help=f"run: the {key} for this ticket's runs, for every task or for the named one")
    parser.add_argument("--detach", action="store_true", help="run: return at once and leave the run in the background")
    parser.add_argument("--timeout", type=int, default=5400, help="seconds for one run")
    parser.add_argument("--defer-cleanup", metavar="REASON", help="finish: why cleanup must wait")
    args = parser.parse_args(argv)
    try:
        project = args.project.resolve()
        pipeline, tasks = load_pipeline(project)
        if args.ticket is not None and not re.fullmatch(r"[1-9][0-9]*", args.ticket):
            raise FactoryError("Use the GitHub issue number, for example 123")
        if args.command == "run" and args.ticket is None:
            raise FactoryError("Name the assigned GitHub issue")
        ticket = Ticket(project, args.ticket, args.spec) if args.ticket else None
        if args.command not in ("run", "status") and ticket is None:
            raise FactoryError(f"{args.command} needs a ticket")
        if args.command == "status":
            for item in [ticket] if ticket else tickets_in(project, args.tickets):
                print(status_line(item))
            return 0
        if args.command == "stop":
            if not ticket.running():
                print(f"{ticket.name} is not running")
                return 0
            pid = ticket.state().get("pid")
            if pid:  # the lock is held, so this pid is the run
                os.kill(pid, signal.SIGTERM)
            for _ in range(150):
                if not ticket.running():
                    break
                time.sleep(0.2)
            print(f"Stopped {ticket.name}; run it again to continue from {ticket.stage()}")
            return 0
        if args.command == "preserve":
            if not ticket.state():
                raise FactoryError(f"No recorded run for {ticket.ref}")
            held = ticket.lock()
            if held is None:
                raise FactoryError(f"{ticket.name} is still running")
            with held:
                ticket.preserve_legacy_run()
            print(status_line(ticket))
            return 0
        if args.command == "finish":
            finish(ticket, args.defer_cleanup)
            print(status_line(ticket))
            return 0
        if args.command == "wait":
            while not report(ticket) and ticket.running():  # return at each finished attempt and at the end
                time.sleep(2)
            report(ticket)
            print(status_line(ticket))
            return 0
        if args.detach:
            if ticket and ticket.running():
                raise FactoryError(f"{ticket.name} is already running")
            again = [sys.executable, str(Path(__file__).resolve()), *[arg for arg in (argv or sys.argv[1:]) if arg != "--detach"]]
            folder = ticket.folder if ticket else project / ".factory"
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / "run.log").open("a") as out:
                child = subprocess.Popen(again, cwd=Path.cwd(), stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                                         start_new_session=True)
            while ticket and child.poll() is None and not ticket.running():
                time.sleep(0.05)  # return once the run holds the ticket, so a wait that follows sees it
            if child.poll() not in (None, 0):
                raise FactoryError(f"The run did not start; see {folder / 'run.log'}")
            print(f"Started in the background (pid {child.pid}); follow it with status")
            return 0

        def stop(*_):
            raise Stopped()
        for sign in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sign, stop)
        if ticket:
            def first_stage():
                said = ticket.state().get("choices", {})
                for key in CHOICES:
                    for word in getattr(args, key):
                        name, _, value = word.rpartition("=")
                        if name and name not in {item["name"] for item in tasks}:
                            raise FactoryError(f"No task named {name} in the pipeline")
                        said.setdefault(key, {})[name or "*"] = value
                ticket.update(choices=said)
                current = ticket.stage()
                if args.stage:
                    ticket.set_stage(args.stage)
                elif current == BLOCKED and ticket.state().get("blocked_at"):
                    ticket.set_stage(ticket.state()["blocked_at"])  # the owner dealt with the block; take the task again
                elif current is None and tasks:
                    ticket.set_stage(tasks[0]["when"])
            lead(pipeline, tasks, ticket, args.timeout, first_stage)
            return 0
        while any([lead(pipeline, tasks, item, args.timeout) for item in tickets_in(project, args.tickets)]):
            pass
        return 0
    except Stopped:
        print("factory: stopped", file=sys.stderr)
        return 130
    except FactoryError as error:
        print(f"factory: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
