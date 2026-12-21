"""Exercise the installed pipeline using a disposable repository and offline workers."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(".agents/skills/run-pipeline")


class PlatformPipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.repo, self.work = root / "repo", root / "work"
        self.repo.mkdir()
        binaries = root / "bin"
        binaries.mkdir()
        self.env = dict(os.environ, PATH=f"{binaries}:{os.environ['PATH']}",
                        FACTORY_AGENT=str(binaries / "worker"), PYTHONDONTWRITEBYTECODE="1")

        def command(name, body):
            path = binaries / name
            path.write_text("#!/bin/sh\nset -eu\n" + body)
            path.chmod(0o755)

        command("pnpm", """
if [ "$1" = docs:check ]; then exit 0; fi
test "$*" = "ci:wait --repo sachkov-inside/platform --pr 42 --sha $(git rev-parse HEAD) --timeout-seconds 120"
test "${CI_RESULT:-SUCCESS}" = SUCCESS
""")
        command("worker", """
case "$FACTORY_TASK" in
  implement) echo "$1" > "$FACTORY_HANDOFF.prompt"; echo review > "$FACTORY_HANDOFF"; git commit --quiet --allow-empty -m ticket; printf 'Commit: %s\\nReviewed with checks\\n' "$(git rev-parse HEAD)" > "$FACTORY_REPORT" ;;
  rework) if [ "${NOOP:-no}" != yes ]; then printf 'Commit: %s\\nAddressed feedback\\n' "$(git rev-parse HEAD)" > "$FACTORY_REPORT"; fi ;;
  verify) test -s "$FACTORY_PREVIOUS_RESULT"; if [ "${DIRTY:-no}" = yes ]; then touch changed; fi; printf 'Verdict: %s\\nCommit: %s\\nObserved expected outcome\\n' "${VERDICT:-PASS}" "$(git rev-parse HEAD)" > "$FACTORY_REPORT" ;;
  deliver) test -s "$FACTORY_PREVIOUS_RESULT"; test -s "$FACTORY_VERIFICATION_REPORT" ;;
  *) exit 1 ;;
esac
""")
        gh = binaries / "gh"
        gh.write_text(f"#!{sys.executable}\n" + """
import json, os, subprocess, sys
def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()
action = sys.argv[1:3]
if action == ["api", "graphql"]:
    if os.environ.get("GITHUB_OFFLINE"):
        sys.exit("offline")
    children = [{"subIssues": {"totalCount": n}} for n in json.loads(os.getenv("CHILDREN", "[]"))]
    result = [{"data":{"repository":{"issue":{"labels":{"nodes":[],"pageInfo":{"hasNextPage":False}},"subIssues":{"nodes":children}}}}}]
elif action == ["pr", "view"]:
    result = dict(number=42, url="https://github.com/sachkov-inside/platform/pull/42",
                  closingIssuesReferences=[{"url":"https://github.com/sachkov-inside/platform/issues/17"}], state="OPEN", isDraft=True, isCrossRepository=False, baseRefName="main",
                  headRefName=git("branch", "--show-current"), headRefOid=git("rev-parse", "HEAD"),
                  autoMergeRequest=None, labels=[{"name":"attention:none"}],
                  body="<!-- run-pipeline: owner approval required -->")
    result.update(json.loads(os.getenv("PR_CHANGES", "{}")))
elif sys.argv[1] == "api" and sys.argv[-1].endswith("/pulls"):
    result = [[{"number":42,"merged_at":"2026-01-01","head":{"sha":git("rev-parse","HEAD"),
                "ref":git("branch","--show-current")}}]]
elif action == ["issue", "view"]:
    result = {"state":"CLOSED", "stateReason":"NOT_PLANNED"}
elif action == ["pr", "list"]:
    result = []
else:
    sys.exit("Unexpected host mutation")
print(json.dumps(result))
""")
        gh.chmod(0o755)
        config = Path("docs/agents/pipeline.toml")
        (self.repo / config.parent).mkdir(parents=True)
        shutil.copyfile(ROOT / config, self.repo / config)
        shutil.copytree(ROOT / SKILL, self.repo / SKILL, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("owned-process.py", "owned-process/ownership.py", "heavy-check/lock.py",
                     "heavy-check/processes.py"):
            target = self.repo / "scripts" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "scripts" / name, target)
        def git(*args):
            subprocess.run(["git", *args], cwd=self.repo, capture_output=True, check=True)
        git("init", "-b", "main")
        git("config", "user.name", "Fixture")
        git("config", "user.email", "fixture@example.invalid")
        git("config", "core.hooksPath", "/dev/null")
        git("add", ".")
        git("commit", "-m", "baseline")
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        git("worktree", "add", "-b", "feat/17-example", str(self.work))
        self.state = self.repo / ".git/run-pipeline/17/state.json"

    def run_ticket(self, *args, cwd=None, reference="17"):
        return subprocess.run([sys.executable, str(SKILL / "orchestrator.py"), "run", reference, *args],
                              cwd=cwd or self.work, env=self.env, capture_output=True, text=True)

    def test_issue_url_detects_spec_and_resumes_by_number_offline(self):
        self.env["CHILDREN"] = "[0, 0]"
        self.run_ticket(reference="https://github.com/sachkov-inside/platform/issues/17").check_returncode()
        self.assertTrue(self.state.with_name("handoff.md.prompt").read_text().startswith("/implement-spec "))
        self.env["GITHUB_OFFLINE"] = "1"
        self.run_ticket(reference="#17").check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["stage"], "needs-owner")

    def test_leaf_and_unsupported_references(self):
        self.assertNotEqual(self.run_ticket(reference="https://github.com/other/repo/issues/17").returncode, 0)
        self.env["CHILDREN"] = "[2]"
        self.assertNotEqual(self.run_ticket().returncode, 0)
        self.assertNotEqual(self.run_ticket("--spec").returncode, 0)
        self.assertNotIn("spec", json.loads(self.state.read_text()) if self.state.exists() else {})
        self.env["CHILDREN"] = "[]"
        self.run_ticket().check_returncode()
        self.assertTrue(self.state.with_name("handoff.md.prompt").read_text().startswith("/implement "))

    def test_unknown_stage_and_wrong_task_branch_fail(self):
        self.assertNotEqual(self.run_ticket("--stage", "rewrok").returncode, 0)
        self.assertNotEqual(self.run_ticket(reference="18").returncode, 0)

    def test_blocked_cannot_finish_as_merged(self):
        self.env["VERDICT"] = "FAIL"
        self.assertNotEqual(self.run_ticket().returncode, 0)
        result = subprocess.run([sys.executable, str(SKILL / "orchestrator.py"), "finish", "17"],
                                cwd=self.work, env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(json.loads(self.state.read_text())["stage"], "blocked")

    def test_green_ci_and_attention_none_wait_for_owner_even_on_resume(self):
        self.env["CHILDREN"] = "[0]"
        self.run_ticket("--spec").check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["stage"], "needs-owner")
        journal = self.state.with_name("runs.jsonl")
        attempts = journal.read_text()
        self.assertEqual([json.loads(line)["task"] for line in attempts.splitlines()],
                         ["implement", "verify", "deliver"])
        self.run_ticket().check_returncode()
        self.assertEqual(journal.read_text(), attempts)

    def test_draft_and_ci_must_match_verified_delivery(self):
        self.run_ticket().check_returncode()
        for override in ({"isDraft": False}, {"headRefOid": "other"}, {"state": "MERGED"},
                         {"autoMergeRequest": {}}, {"body": ""}, {"labels": []}, {"closingIssuesReferences": []}):
            with self.subTest(override=override):
                self.env["PR_CHANGES"] = json.dumps(override)
                self.assertNotEqual(self.run_ticket("--stage", "rework").returncode, 0)
                self.assertEqual(json.loads(self.state.read_text())["blocked_at"], "delivery")
                del self.env["PR_CHANGES"]
                self.run_ticket().check_returncode()
                self.assertEqual(json.loads(self.state.read_text())["stage"], "needs-owner")
        self.env.update(PR_CHANGES="{}", CI_RESULT="PENDING")
        self.assertNotEqual(self.run_ticket("--stage", "rework").returncode, 0)
        self.assertEqual(json.loads(self.state.read_text())["stage"], "blocked")

    def finish(self, *args):
        return subprocess.run([sys.executable, str(SKILL / "orchestrator.py"), "finish", "17", *args],
                              cwd=self.work, env=self.env, capture_output=True, text=True)

    def test_occupied_worktree_prevents_start(self):
        import fcntl
        gitdir = subprocess.check_output(["git", "rev-parse", "--absolute-git-dir"],
                                         cwd=self.work, text=True).strip()
        with (Path(gitdir) / "run-pipeline.lock").open("a") as lease:
            fcntl.flock(lease, fcntl.LOCK_EX)
            self.assertIn("owns this worktree", self.run_ticket().stderr)
            self.assertFalse(self.state.with_name("runs.jsonl").exists())
            self.assertNotIn("worktree", json.loads(self.state.read_text()))

    def test_fresh_rework_and_verified_merge(self):
        self.run_ticket().check_returncode()
        previous = json.loads(self.state.read_text())["implementation_report"]
        self.env["NOOP"] = "yes"
        self.assertNotEqual(self.run_ticket("--stage", "rework").returncode, 0)
        self.assertEqual(json.loads(self.state.read_text())["blocked_at"], "rework")
        del self.env["NOOP"]
        self.run_ticket().check_returncode()
        self.assertNotEqual(json.loads(self.state.read_text())["implementation_report"], previous)
        self.assertNotEqual(self.finish().returncode, 0)
        self.env["PR_CHANGES"] = json.dumps({"state":"MERGED","headRefOid":"other"})
        self.assertNotEqual(self.finish().returncode, 0)
        self.env["PR_CHANGES"] = json.dumps({"state":"MERGED"})
        self.finish().check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["stage"], "done")

    def test_cancelled_issue_and_reverification_after_interrupted_delivery(self):
        self.env["CI_RESULT"] = "PENDING"
        self.assertNotEqual(self.run_ticket().returncode, 0)
        subprocess.run(["git", "commit", "--allow-empty", "-m", "CI fix"], cwd=self.work, check=True,
                       capture_output=True)
        self.env["CI_RESULT"] = "SUCCESS"
        self.run_ticket().check_returncode()
        attempts = self.state.with_name("runs.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(row)["task"] for row in attempts[-2:]], ["verify", "deliver"])
        self.env["PR_CHANGES"] = json.dumps({"state":"MERGED"})
        self.assertNotEqual(self.finish("--cancel").returncode, 0)
        self.env["PR_CHANGES"] = json.dumps({"state":"CLOSED"})
        self.finish("--cancel").check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["stage"], "cancelled")

    def test_worker_group_closes_on_exit_timeout_and_owner_stop(self):
        # The child keeps a connection until killed. EOF observes cleanup even after its parent exits.
        probe = self.repo.parent / "probe.py"
        probe.write_text("""
import os, signal, socket, subprocess, sys
if sys.argv[1] == "child":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    stream = socket.create_connection(("127.0.0.1", int(os.environ["PROBE_PORT"])))
    print("connected", flush=True)
    stream.recv(1)
else:
    child = subprocess.Popen([sys.executable, __file__, "child"], stdout=subprocess.PIPE)
    child.stdout.readline()
    if os.environ["PROBE_MODE"] != "exit":
        signal.pause()
""")
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            server.listen()
            server.settimeout(10)
            for mode in ("exit", "timeout", "stop", "kill"):
                with self.subTest(mode=mode):
                    env = dict(self.env, FACTORY_AGENT=f"{sys.executable} {probe}",
                               PROBE_PORT=str(server.getsockname()[1]), PROBE_MODE=mode)
                    args = [sys.executable, str(SKILL / "orchestrator.py"), "run", "17",
                            "--timeout", "2" if mode == "timeout" else "20"]
                    with subprocess.Popen(args, cwd=self.work, env=env,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as run:
                        connection, _ = server.accept()
                        with connection:
                            if mode == "stop":
                                duplicate = self.run_ticket()
                                self.assertNotEqual(duplicate.returncode, 0)
                                self.assertIn("already running", duplicate.stderr)
                                stop = subprocess.run([sys.executable, str(SKILL / "orchestrator.py"),
                                                       "stop", "17"], cwd=self.work, env=self.env,
                                                      capture_output=True, text=True, timeout=20)
                                stop.check_returncode()
                                self.assertIn("Stopped 17", stop.stdout)
                            elif mode == "kill":
                                run.kill()
                            run.wait(timeout=10)
                            connection.settimeout(12)
                            self.assertEqual(connection.recv(1), b"")
                            last = json.loads(self.state.with_name("runs.jsonl").read_text().splitlines()[-1])
                            if mode in ("exit", "timeout"):
                                self.assertEqual(last["agent_exit"], 0 if mode == "exit" else 124)
                            elif mode == "stop":
                                self.assertTrue(last["stopped"])

    def test_legacy_delivery_can_recover_pr_after_cleanup(self):
        self.run_ticket().check_returncode()
        state = json.loads(self.state.read_text())
        state.pop("pr")
        state.pop("implementation_report")
        self.state.write_text(json.dumps(state))
        self.assertNotEqual(self.run_ticket().returncode, 0)
        self.assertEqual(json.loads(self.state.read_text())["pr"]["number"], 42)
        state.update(stage="done", worktree=None, branch=None)
        self.state.write_text(json.dumps(state))
        self.env["PR_CHANGES"] = json.dumps({"state":"MERGED"})
        self.finish().check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["outcome"], "done")

    def test_wait_preserves_preflight_failure(self):
        self.env["GITHUB_OFFLINE"] = "yes"
        self.assertNotEqual(self.run_ticket().returncode, 0)
        result = subprocess.run([sys.executable, str(SKILL / "orchestrator.py"), "wait", "17"],
                                cwd=self.work, env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("offline", result.stdout)

    def test_uncommitted_verification_cannot_reach_delivery(self):
        self.env["DIRTY"] = "yes"
        self.assertNotEqual(self.run_ticket().returncode, 0)
        self.assertEqual(json.loads(self.state.read_text())["blocked_at"], "verify")
        self.assertFalse((self.repo / ".factory").exists())

    def test_verification_failure_and_primary_checkout_stop(self):
        self.assertNotEqual(self.run_ticket(cwd=self.repo).returncode, 0)
        self.env["VERDICT"] = "FAIL"
        self.assertNotEqual(self.run_ticket().returncode, 0)
        self.assertEqual(json.loads(self.state.read_text())["blocked_at"], "verify")


if __name__ == "__main__":
    unittest.main()
