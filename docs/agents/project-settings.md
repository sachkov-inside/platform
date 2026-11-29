# Agent Kit project settings

Apply the route for the assigned task in the [root instructions](../../AGENTS.md#process).
Write to the owner in Russian and write agent instructions in English.

- Ticket or whole specification: use [GitHub Issues](issue-tracker.md) and the [implementation procedure](implementation.md).
- Application verification: use `verify-platform` under [human participation](human-review.md#verification).
- Delivery: use `deliver` with Platform’s [ship contract](ship.md) and [PR format](pr.md).
- Explicitly assigned automated run: use `run-pipeline` with the Platform issue number or URL in its task worktree. The [pipeline approval rule](ship.md#pipeline-approval) governs its draft PR.
