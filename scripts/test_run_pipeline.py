"""Exercise the installed pipeline using a disposable repository and offline workers."""
import json
import os
from pathlib import Path
import shutil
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

        command("pnpm", 'test "$*" = docs:check\n')
        command("worker", """
case "$FACTORY_TASK" in
  implement) echo review > "$FACTORY_HANDOFF"; git commit --quiet --allow-empty -m ticket ;;
  verify) printf 'Verdict: %s\\nCommit: %s\\n' "${VERDICT:-PASS}" "$(git rev-parse HEAD)" > "$FACTORY_REPORT" ;;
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
if action == ["pr", "checks"]:
    result = [{"name": "CI Gate", "state": os.getenv("CI_RESULT", "SUCCESS")}]
elif action == ["pr", "view"]:
    result = dict(state="OPEN", isDraft=True, isCrossRepository=False, baseRefName="main",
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
        (self.repo / ".gitignore").write_text("/.factory/\n")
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
        self.state = self.repo / ".factory/17/state.json"

    def run_ticket(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SKILL / "orchestrator.py"), "run", "17", *args],
                              cwd=cwd or self.work, env=self.env, capture_output=True, text=True)

    def test_green_ci_and_attention_none_wait_for_owner_even_on_resume(self):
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

    def test_verification_failure_and_primary_checkout_stop(self):
        self.assertNotEqual(self.run_ticket(cwd=self.repo).returncode, 0)
        self.env["VERDICT"] = "FAIL"
        self.run_ticket().check_returncode()
        self.assertEqual(json.loads(self.state.read_text())["blocked_at"], "verify")


if __name__ == "__main__":
    unittest.main()
