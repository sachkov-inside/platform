# Agent Kit project settings

Apply the route for the assigned task in the [root instructions](../../AGENTS.md#process).
Write to the owner in Russian and write agent instructions in English.

- Work in the task [worktree](delivery.md) and track acceptance in [GitHub Issues](issue-tracker.md). Choose tests under the [testing strategy](testing.md).
- Application verification: use `verify-platform` under [human participation](human-review.md#verification).
- Delivery: use `deliver` with Platform’s [PR format](pr.md) and the permissions below.
- Explicitly assigned automated run: use `run-pipeline` with the Platform issue number or URL in its task worktree.

## Permissions

Apply standing and task-specific permission within its scope until withdrawn, including on resume, without asking again.
Publishing, paid actions and external messages require owner permission.
[Ask the owner](human-review.md#ask-the-owner) when a decision or permission is missing. Silence never grants permission.

- Merge through the [ship process](ship.md) under the [owner-attention status](ship.md#what-the-status-permits).
  For a marked draft, [pipeline approval](ship.md#pipeline-approval) is required even with «Внимание не требуется».
- Only the owner can authorize [reserved actions](owner-attention.md#only-on-the-owners-command).
  For an authorized release, deployment, rollback or production write, take the [production lock](production-lock.md) first.
