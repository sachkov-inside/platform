# Documentation maintenance

Use this contract when a change alters durable product behaviour, domain language, architecture,
public contracts, developer commands, delivery workflows, or agent routing. Each durable fact has
one current source. Documentation records decisions, gates and intent; it does not restate what
code, configs or scripts already show.

Write `AGENTS.md`, `docs/agents/` documents and project-owned skills with `writing-for-agents`;
Agent Kit copies change only through [AGENT-KIT.md](../../.agents/skills/AGENT-KIT.md).

## Choose the authority

| Changed fact | Update |
|---|---|
| Shared sachkov.dev product scope or commercial/access rules | [Shared product brief](../product/README.md) for scope, [access model](../product/access-model.md) for purchase and access rules, [ADR 0040](../adr/0040-unified-product-access.md) for their rationale |
| Platform scope or user-visible application behaviour | `docs/product/platform-mvp-brief.md` and the owning specification when its contract changes |
| Legal text or edition status | `docs/legal/README.md` and the owning versioned document; a move does not change accepted status |
| Domain term, meaning, or relationship | `GLOSSARY.md`; keep implementation and history out of the glossary |
| Hard-to-reverse or surprising trade-off | Add an ADR, or let the replacement ADR supersede the old decision explicitly; do not rewrite accepted history as if it never happened |
| Mechanically detectable coding requirement | Owning lint, type, architecture, or test check and its negative fixtures |
| Repository-wide coding judgement | Root `CODING_STANDARDS.md`; keep it a short review router and shared contract |
| Backend module seam, slice layout, DI, persistence, REST, or import judgement | `apps/backend/CODING_STANDARDS.md` for review criteria and the relevant ADR for rationale |
| Web slice, runtime, transport, server-state, mutation, or UI judgement | `apps/web/CODING_STANDARDS.md` for review criteria and the relevant ADR for rationale |
| Telegram-specific coding judgement | `apps/telegram/CODING_STANDARDS.md` |
| Module-local behaviour or implementation detail | Owning code and focused tests; explain non-obvious reasons beside the code |
| REST contract | Controller schemas, generated OpenAPI, and the generated Web client; `pnpm api:check` owns drift detection |
| MCP tool set | The registering module and the generated `apps/backend/mcp/tool-surface.json`; `pnpm mcp:check` owns drift detection |
| Development, test, run, configuration, or deployment procedure | The owning README or runbook; keep exact executable commands in package/config files |
| Agent trigger, routing, delivery, verification, or completion rule | The nearest `AGENTS.md` or `docs/agents/` contract; do not copy product/domain explanations into agent files |
| Owner participation: the two acceptances, consequence triggers and their checks, verification, evidence | [Human participation](human-review.md) |
| The owner-attention status, what it permits, its labels and measurement | [Ship](ship.md) |
| Conditions that call the owner before a merge | [Owner attention](owner-attention.md); only the owner changes it |
| PR body shape and attachments | [PR body](pr.md) |
| Owner gates | [Project permissions](project-settings.md#permissions); the list of what runs only on the owner's command in [owner attention](owner-attention.md#only-on-the-owners-command) |
| Pipeline skill | Selected shared folders use Agent Kit through the manifest; retained project variants keep their recorded source. `.agents/skills/AGENT-KIT.md` and `PIPELINE.md` record the split |

Code, schemas, generated contracts, and tests may be the complete authority for a local
implementation detail. In that case, say `None — code/schema/tests are the authority` in the pull
request instead of making a no-op documentation edit.

## Close the change

List the changed durable facts from the final diff, update each in exactly one authority from the
table above, and name the result in the pull request. Then:

1. Update `AGENTS.md` only when the agent's trigger, routing, rule, verification command, or
   completion criterion changed.
2. Run `pnpm docs:check`, then the focused verification for the changed surface.

Completion means every changed durable fact has one named authority, every local agent pointer
resolves, superseded decisions are not presented as current instructions, generated contracts have
no drift, and `pnpm docs:check` passes.
