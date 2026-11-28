"""Accept an explicitly owner-gated draft at the verified Platform commit."""
import json
import os
import subprocess
import sys


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def check():
    head = os.environ["FACTORY_VERIFIED_HEAD"]
    if not head or output("git", "rev-parse", "HEAD") != head:
        return "Delivery changed HEAD; fresh verification is required"
    branch = output("git", "branch", "--show-current")
    checks = json.loads(output("gh", "pr", "checks", branch, "--required", "--json", "name,state"))
    if not any(row["name"] == "CI Gate" and row["state"] == "SUCCESS" for row in checks):
        return "CI Gate has not passed"
    if any(row["state"] not in {"SUCCESS", "SKIPPED", "NEUTRAL"} for row in checks):
        return "A required check has not passed"

    fields = "state,isDraft,isCrossRepository,baseRefName,headRefName,headRefOid,autoMergeRequest,body,labels"
    pr = json.loads(output("gh", "pr", "view", branch, "--json", fields))
    if (pr["state"], pr["isDraft"], pr["isCrossRepository"], pr["autoMergeRequest"]) != ("OPEN", True, False, None):
        return "Expected an open same-repository draft with auto-merge disabled"
    if (pr["baseRefName"], pr["headRefName"], pr["headRefOid"]) != ("main", branch, head):
        return "The draft does not match the verified branch and commit"
    if "<!-- run-pipeline: owner approval required -->" not in pr["body"].splitlines():
        return "The draft is missing the pipeline approval marker"
    statuses = {"attention:none", "attention:decision", "attention:required"}
    if sum(label["name"] in statuses for label in pr["labels"]) != 1:
        return "The draft needs its final owner-attention classification"
    return None


if __name__ == "__main__":
    sys.exit(check())
