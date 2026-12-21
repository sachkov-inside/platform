# Agent Kit installation

The [manifest](../skills-manifest.json) selects the shared skills from
[Agent Kit](https://github.com/KirillSachkov/agent-kit). The [lock](../skills-lock.json)
records each revision and whole-folder identity, including license notices.
Codex discovers the installed copies in this folder. Claude reads the same copies through
the project's relative alias. A fresh Platform checkout contains the complete runtime.

[Project settings](../../docs/agents/project-settings.md) connect the Kit to Platform.
[Pipeline](PIPELINE.md) records project-owned skills and selection exclusions.
The [normalization record](../../docs/verification/agent-kit-normalization.md) preserves the
original migration and reconciliation history.

## Update

Use Python 3.11+ and a Kit checkout containing the selected revision. From that checkout,
select the manifest's named skills with `tools/skills.py select` at a full commit SHA
for both clients. Preview, install, and run `tools/skills.py check` against the Platform
worktree. Review changes in dependencies, native invocation policies and project contracts
before accepting the update. Preserve unmanaged folders and reconcile any local edits.
