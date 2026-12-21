"""Check a new attempt's SHA and substantive handoff before advancing."""
import os
from pathlib import Path
import subprocess
import sys


def check():
    report = Path(os.environ["FACTORY_REPORT"])
    if not report.is_file():
        return "The current attempt has no report"
    lines = report.read_text().splitlines()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if [line for line in lines if line.startswith("Commit:")] != [f"Commit: {head}"]:
        return "The attempt report must identify the current full commit"
    if not any(line.strip() for line in lines if not line.startswith(("Verdict:", "Commit:"))):
        return "Record the observed result, evidence or disposition in the attempt report"
    if os.environ["FACTORY_TASK"] == "verify":
        verdict = [line for line in lines if line.startswith("Verdict:")]
        if verdict not in (["Verdict: PASS"], ["Verdict: PASS+NOTES"]):
            return "Verification did not pass"
    return None


if __name__ == "__main__":
    failure = check()
    if failure:
        print(failure, file=sys.stderr)
        sys.exit(3)
