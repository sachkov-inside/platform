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
  implement) echo "$1" > "$FACTORY_HANDOFF.prompt"; echo review > "$FACTORY_HANDOFF"; git commit --quiet --allow-empty -m ticket ;;
  verify) if [ "${DIRTY:-no}" = yes ]; then touch changed; fi; printf 'Verdict: %s\\nCommit: %s\\n' "${VERDICT:-PASS}" "$(git rev-parse HEAD)" > "$FACTORY_REPORT" ;;
  deliver) : ;;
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
    result = dict(number=42, state="OPEN", isDraft=True, isCrossRepository=False, baseRefName="main",
                  headRefName=git("branch", "--show-current"), headRefOid=git("rev-parse", "HEAD"),
                  autoMergeRequest=None, labels=[{"name":"attention:none"}],
                  body="<!-- run-pipeline: owner approval required -->")
    result.update(json.loads(os.getenv("PR_CHANGES", "{}")))
else:
    sys.exit("Unexpected host mutation")
print(json.dumps(result))
""")
        gh.chmod(0o755)
        config = Path("docs/agents/pipeline.toml")
        (self.repo / config.parent).mkdir(parents=True)
        shutil.copyfile(ROOT / config, self.repo / config)
        shutil.copytree(ROOT / SKILL, self.repo / SKILL, ignore=shutil.ignore_patterns("__pycache__"))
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
        self.assertFalse(self.state.exists())
        self.env["CHILDREN"] = "[]"
        self.run_ticket().check_returncode()
        self.assertTrue(self.state.with_name("handoff.md.prompt").read_text().startswith("/implement "))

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
                         {"autoMergeRequest": {}}, {"body": ""}, {"labels": []}):
            with self.subTest(override=override):
                self.env["PR_CHANGES"] = json.dumps(override)
                self.run_ticket("--stage", "delivery").check_returncode()
                self.assertEqual(json.loads(self.state.read_text())["stage"], "blocked")
        self.env.update(PR_CHANGES="{}", CI_RESULT="PENDING")
        self.run_ticket().check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["stage"], "blocked")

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
            for mode in ("exit", "timeout", "stop"):
                with self.subTest(mode=mode):
                    env = dict(self.env, FACTORY_AGENT=f"{sys.executable} {probe}",
                               PROBE_PORT=str(server.getsockname()[1]), PROBE_MODE=mode)
                    args = [sys.executable, str(SKILL / "orchestrator.py"), "run", "17",
                            "--stage", "ready", "--timeout", "2"]
                    with subprocess.Popen(args, cwd=self.work, env=env,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as run:
                        connection, _ = server.accept()
                        with connection:
                            if mode == "stop":
                                run.terminate()
                            run.wait(timeout=10)
                            connection.settimeout(5)
                            self.assertEqual(connection.recv(1), b"")

    def test_uncommitted_verification_cannot_reach_delivery(self):
        self.env["DIRTY"] = "yes"
        self.run_ticket().check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["blocked_at"], "verify")
        self.assertFalse((self.repo / ".factory").exists())

    def test_verification_failure_and_primary_checkout_stop(self):
        self.assertNotEqual(self.run_ticket(cwd=self.repo).returncode, 0)
        self.env["VERDICT"] = "FAIL"
        self.run_ticket().check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["blocked_at"], "verify")


if __name__ == "__main__":
    unittest.main()
