# Agent Kit project settings

Use Platform's contracts when applying a shared procedure. An explicit assignment starts work.
The owner can invoke `implement` for a ticket, `implement-spec` for a whole specification and
`deliver` for a committed branch. For an ordinary assignment follow the same implementation
steps under the root instructions. Write to the owner in Russian and write agent instructions
in English.

- **Workplace and tracker.** Use the task worktree and branch in [delivery](delivery.md).
  Track work in [GitHub Issues](issue-tracker.md) with the project's [labels](triage-labels.md)
  and [domain vocabulary](domain.md).
- **Implementation.** [Implementation](implementation.md) owns the acceptance criteria,
  commit-before-review order and corrections. Use the established [test seams](testing.md)
  and the [local and CI checks](../../AGENTS.md#commands). For a whole specification follow
  [coordinated execution](coordinated-execution.md) through one integration branch and final PR.
- **Verification and evidence.** Follow [human participation](human-review.md#verification)
  for applicability, independent verification and evidence. Use `verify-platform` for application scenarios and keep its manifest and artifacts in
  the worktree evidence directory. Attach the results under the [PR body contract](pr.md).
- **Delivery.** Use the Platform draft PR template and keep the draft pending through review,
  verification and final-head CI. The [ship contract](ship.md) owns classification by the
  project-specific `owner-attention` skill, owner decisions and the merge queue. Apply that
  contract before marking a PR ready or merging. [Delivery](delivery.md#handoff) owns cleanup.

For an explicitly assigned automated run, use `run-pipeline` with a Platform issue number or GitHub issue URL in its own task worktree. The first run selects ticket or specification from the native sub-issue hierarchy. [Pipeline approval](ship.md#pipeline-approval) governs its final draft PR.
