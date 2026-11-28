# Pipeline

Platform installs its shared engineering procedures from Agent Kit. See
[AGENT-KIT.md](AGENT-KIT.md) for the source, complete selection and update procedure.
The manifest and lock own installation; project rules live in root AGENTS.md and docs/agents.

## Project rules

- `implement`, `tdd`, `code-review`: [implementation](../../docs/agents/implementation.md).
- `deliver`: [ship](../../docs/agents/ship.md). `pr`: [PR body](../../docs/agents/pr.md).
- Human participation for `to-spec`, `to-tickets`, `code-review`, `pr`, `implement-spec` and
  `deliver`: [human participation](../../docs/agents/human-review.md).
- `prototype`: [frontend delivery](../../docs/agents/frontend-delivery.md#prototypes).
- `to-spec`, `to-tickets`, `triage`: tracker and ticket location in
  [issue tracker](../../docs/agents/issue-tracker.md); readiness roles and the rejected-request
  record in [triage labels](../../docs/agents/triage-labels.md).
- `implement-spec`: [coordinated execution](../../docs/agents/coordinated-execution.md), including
  the exploration-note and evidence locations.
- `setup-project`: root AGENTS.md owns the shared configuration; `pnpm docs:check`
  rejects `CLAUDE.md`.
- `retro`: [owner corrections](../../docs/agents/owner-corrections.md).

## Provenance and exclusions

Before normalization, project variants came from workspace
`979a7ec3ee9cf140efab613864c6f1803425547a`, upstream
`a496f5513d4a4cf889bc48e189e579f4b0bdf6aa`, recorded in
[#1915](https://github.com/sachkov-inside/platform/issues/1915).
Git history at the migration base in the normalization record preserves the adaptations.

Owner decision 3 of #1674 excluded `ask-matt`, `grill-me` and `teach`.
Agent Kit renamed `ask-matt` to `ask`; `ask` stays excluded under that same decision.
No installed procedure calls the excluded name or requires an `ask` alias.

## Outside the pipeline

Platform retains `ai-models-refresh`, `impeccable`, `vercel-react-best-practices`,
`modern-web-guidance`, `session-cleanup`, `local-stand`, `verify-platform` and `owner-attention`. `deliver` starts
`owner-attention` under [ship](../../docs/agents/ship.md#owner-attention).

## Experimental pipeline

Invoke `run-pipeline` explicitly to run implementation, verification and delivery in fresh sessions. The [tasks](../../docs/agents/pipeline.toml) stop at a classified draft PR. The [pipeline approval rule](../../docs/agents/ship.md#pipeline-approval) applies to every such PR. The project-owned adapter derives from [Agent Kit’s experiment at the installed revision](https://github.com/KirillSachkov/agent-kit/tree/af7d0f5b6e9aced68587b09d2c706201fbdc0e1c/experiments/factory/skill/run-pipeline). Reconcile its Platform worktree and numeric issue handling when updating it.
