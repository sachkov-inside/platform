---
name: run-pipeline
description: "Lead an agreed ticket or spec through the project's pipeline until it waits for the owner."
disable-model-invocation: true
---

Lead the ticket or spec the user named through the tasks in `docs/agents/pipeline.toml`, from its current stage to a stage no task starts from. If the pipeline file is missing, say so and stop.

`orchestrator.py`, beside this file, does the leading: it uses the ticket’s assigned worktree, starts one run per task in a fresh session of the client, runs each task's check and records the stage. Prepare or reuse the assigned Platform worktree under the delivery contract. Pass the owner’s issue number, #number or Platform GitHub issue URL to the CLI. Keep the integration branch for a spec. Use docs/agents/ship.md#pipeline-approval for all workers and rework. While a worker is running, leave its branch to the worker. You start it, answer for it and pass the owner's words on. Do none of the tasks yourself.

Call it by its path with Python 3.11 or newer, from the project root.

- **Start or continue:** `python3 .agents/skills/run-pipeline/orchestrator.py run <ticket> --detach`. On first run the CLI reads native sub-issues: a leaf uses implement and a specification with child tickets uses implement-spec. It remembers that choice when resuming. A blocked run exits with code 2. Continue with the same issue after addressing the cause. The branch name must include the assigned issue as required by the Platform delivery contract.
- **Follow:** after a start, stay with the ticket until its run ends. Call `python3 .agents/skills/run-pipeline/orchestrator.py wait <ticket>` again and again: each call returns when an attempt finishes or the run ends, and prints what finished and the status line. After each call tell the user in one line what happened; give a failed attempt's reason in plain words. Treat blocked as a failed run and needs-owner as successful delivery to the owner. If your client cuts a long call short, call it again: nothing is lost. Stop when the status line says `not running`. End your turn earlier only when the user asks to be left alone.
- **Models:** each task runs on the client, model and effort the pipeline gives it. When the user names others for this ticket, pass them at the start: `--model <model>` for every task, `--model <task>=<model>` for one, and `--agent` and `--effort` the same way. The ticket keeps them until it ends.
- **Status:** when asked, run `python3 .agents/skills/run-pipeline/orchestrator.py status` and say each ticket's stage, the running task and the last result.
- **Stop:** `python3 .agents/skills/run-pipeline/orchestrator.py stop <ticket>`. It returns when the run has ended.
- **Feedback on the result:** post the owner's words as a comment on the ticket's PR, then start the ticket with `--stage rework`.
- **Approval:** after explicit approval of this verified PR result is recorded in the PR under the Platform ship contract, call the Skill tool with "deliver" for the ticket's PR: it merges at the head the owner checked and clears what the work left, as the project settings say. Then `python3 .agents/skills/run-pipeline/orchestrator.py finish <ticket>` records completion. For an active checkout or other deferred cleanup, pass `--defer-cleanup "reason"`, report the retained path and branch, and repeat finish from the primary checkout after clearing them. When the owner drops the ticket, close its PR, close the issue as not planned, then use `finish <ticket> --cancel` and clean up under the same settings.
- **A changed ticket:** stop it, let the owner change the ticket in the tracker, then start it again.

## Findings outside the ticket

A defect or gap that you or a run found, and that the ticket's acceptance criteria do not cover, belongs in the issue tracker, not only in the chat. Tell the owner what you found, then file each one the way the tracker settings say, with how it was found and how to reproduce it, and give the links. Fix it within this ticket only when the owner says so: append the owner’s decision to handoff.md. Resume a blocked stage with `run <ticket>`, including when a draft already exists. Use rework for owner feedback on a result in needs-owner.

## Report

When the run ends, say the stage the ticket ended in. For a stage that waits for the owner, give the PR link and what the owner decides. Use the PR URL from status and the accepted implementation and verification reports named by state.json. Read handoff.md for extra notes when present. Account for each limitation, follow-up and approved scope change in the PR and owner summary.

For `blocked`, read the check output the failed attempt names, in the records directory printed by status or wait. Say the task, the cause in plain words, whether the work or the environment failed, and what you would change. Change the project, the pipeline or the orchestrator only on the user's word.
