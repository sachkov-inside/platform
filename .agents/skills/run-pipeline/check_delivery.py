"""Observe the linked Platform PR and accept only a CI-verified, owner-gated draft."""
import json
import os
from pathlib import Path
import subprocess
import sys

REPO = "sachkov-inside/platform"


def host(command, *args, cwd=None):
    return json.loads(subprocess.check_output(["gh", *command.split(), *args, "--repo", REPO],
                                              cwd=cwd, text=True, timeout=30))


def linked_pr(ref, issue, branch, cwd=None):
    fields = ("number,url,state,isDraft,isCrossRepository,baseRefName,headRefName,headRefOid,"
              "autoMergeRequest,body,labels,closingIssuesReferences")
    pr = host("pr view", str(ref), "--json", fields, cwd=cwd)
    if (pr["baseRefName"], pr["headRefName"], pr["isCrossRepository"]) != ("main", branch, False):
        raise ValueError("PR belongs to a different branch or repository")
    issue_url = f"https://github.com/{REPO}/issues/{issue}"
    if not any(item["url"] == issue_url for item in pr["closingIssuesReferences"]):
        raise ValueError(f"The PR must link its assigned issue with Closes #{issue}")
    return pr


def check():
    head = os.environ["FACTORY_VERIFIED_HEAD"]
    if not head or subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() != head:
        raise ValueError("Delivery changed HEAD; fresh verification is required")
    branch = subprocess.check_output(["git", "branch", "--show-current"], text=True).strip()
    issue = os.environ["FACTORY_TICKET"]
    pr = linked_pr(os.environ.get("FACTORY_PR") or branch, issue, branch)
    subprocess.run(["pnpm", "ci:wait", "--repo", REPO, "--pr", str(pr["number"]),
                    "--sha", head, "--timeout-seconds", "120"], check=True)
    pr = linked_pr(pr["number"], issue, branch)
    if (pr["state"], pr["isDraft"], pr["autoMergeRequest"], pr["headRefOid"]) != ("OPEN", True, None, head):
        raise ValueError("Expected an open draft at the verified head with auto-merge disabled")
    if "<!-- run-pipeline: owner approval required -->" not in pr["body"].splitlines():
        raise ValueError("The draft is missing the pipeline approval marker")
    statuses = {"attention:none", "attention:decision", "attention:required"}
    if sum(label["name"] in statuses for label in pr["labels"]) != 1:
        raise ValueError("The draft needs its final owner-attention classification")
    Path(os.environ["FACTORY_DELIVERY"]).write_text(json.dumps({"number": pr["number"], "url": pr["url"]}))


if __name__ == "__main__":
    try:
        check()
    except (ValueError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
