# platform

Session mode: worktree

## Repository role

Platform owns the Membership application, the Telegram application under `apps/telegram`,
shared product/legal documents and the developer process of sachkov.dev. Applications keep separate
processes, databases, migrations and runtime contracts. `REPOSITORIES.md` maps current owners and
historical sources. Build, test and runtime depend only on this repository; a sibling checkout is
never a dependency.

## Process

Questions and discussion get answers; files change only on an explicit request. Readiness labels,
status requests and resumed chats are context, not an assignment.
Keep project instructions in `AGENTS.md` throughout this repository, including when running shared setup skills.
For shared skill configuration, see [Agent Kit project settings](docs/agents/project-settings.md).
Platform contracts take precedence over defaults in the shared skills, including on direct invocation.
A ticket uses the implementation procedure; a whole specification uses `implement-spec`.
After commit and independent review, `deliver` takes the result through verification and PR delivery. [Implementation](docs/agents/implementation.md) owns
commit/review order and the no-ticket acceptance record. [PIPELINE.md](.agents/skills/PIPELINE.md) records the skills' source.

- Choosing, writing or reviewing tests, their seams and substitutes: [testing](docs/agents/testing.md).
- Branches, worktrees, pull requests, blockers and handoff: [delivery](docs/agents/delivery.md).
- Human participation (key scenarios of a specification, consequence triggers, verification,
  evidence): [rules](docs/agents/human-review.md).
- Merge and the owner-attention status that permits it: [ship](docs/agents/ship.md).
  PR body: [pr](docs/agents/pr.md).
- Release, deployment, rollback or a write on the production server: take the
  [production lock](docs/agents/production-lock.md) first.
- Several sessions or workers: [coordinated execution](docs/agents/coordinated-execution.md).
- Issues, specifications, sub-issues, blocking or Wayfinder: [issue tracker](docs/agents/issue-tracker.md).
  Readiness labels: [triage labels](docs/agents/triage-labels.md).
- Product context, terminology or ADR placement: [domain](docs/agents/domain.md).
- Frontend delivery, Storybook review or a prototype: [frontend delivery](docs/agents/frontend-delivery.md).
- Local application review, the shared stand or a light per-agent instance:
  `.agents/skills/local-stand/SKILL.md`.
- Interactive browser work: `agent-browser`, headless, in a session named for the task; never the
  owner's browser or `close --all`. Playwright runs only committed automation: `playwright test` and
  repository scripts and tests.
- Before review, the Standards reviewer reads `CODING_STANDARDS.md` and the `CODING_STANDARDS.md`
  of each changed application.
- After an explicit owner correction: follow [owner corrections](docs/agents/owner-corrections.md).
- A change to durable product behaviour, domain language, architecture, public contracts, developer
  commands, delivery workflows or agent routing: follow the
  [documentation maintenance contract](docs/agents/documentation-maintenance.md), then run `pnpm docs:check`.

## Commands

- Verification: locally an agent runs the focused tests of the changed code and the static checks
  that cover it (for example typecheck, lint, `pnpm format:check`, `pnpm docs:check`). The full
  suite runs on GitHub under the [verification evidence policy](docs/agents/release-evidence.md):
  PR CI runs the checks the change selects on the exact final head, and the merge queue runs
  complete coverage. The whole `pnpm check` and `pnpm check:full` are not local gates; run them, or a
  single stage, only to reproduce or diagnose a failure.
- Docker with Compose runs the primary development stack; host Node.js and pnpm are an optional
  fallback pinned in `.node-version` and `packageManager`.
- Before any repository Compose command, including the Compose smoke, read the
  [local stand runbook](docs/runbooks/local-stand.md) for stand ownership and the guarded recipe.

## Owner gates

[Owner attention](docs/agents/owner-attention.md#only-on-the-owners-command) lists what runs only
on the owner's command. Publishing, paid actions and external messages need the owner's permission.
A merge needs the status «Внимание не требуется» or the owner's «да» in the PR
([ship](docs/agents/ship.md#owner-attention)). Standing or task-specific permission covers its stated scope until withdrawn;
follow it without asking again. A resumed session keeps the existing permission for its assigned work.
Waiting for an answer is never consent.

## Human-facing text

- In Russian, prefer ordinary Russian words to optional English terms. Keep code, commands, exact
  product or API names and established project terms; use only established abbreviations.
- Use periods, commas or parentheses in place of em dashes in replies and new human-facing copy,
  including site text.
- When offering a choice, name the decision, give each option a short everyday label and one
  sentence on what it changes, and mark the recommendation with its reason. When a choice depends
  on unmeasured facts, state the deciding criterion and what each outcome means.
