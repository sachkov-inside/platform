# platform
sachkov.dev membership platform

## Product and application contract

Platform owns Membership, the Telegram application and the shared sachkov.dev documents.
[The repository map](REPOSITORIES.md) records ownership and the history of the import.

- [sachkov.dev product brief](docs/product/README.md): common product scope and links to access/payment rules;
- [legal index](docs/legal/README.md): document versions and accepted status;
- [migration map](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/migrations/958-shared-documents.md): disposition and provenance of all 97 source files.

- [`docs/product/platform-mvp-brief.md`](docs/product/platform-mvp-brief.md): canonical product scope;
- [`docs/specifications/platform-v1.md`](docs/specifications/platform-v1.md): modules, logical model,
  flows, application NFR, production foundation order and ADR inputs;
- [`GLOSSARY.md`](GLOSSARY.md): canonical application terminology.

## Architecture

Application code lives in three workspace directories:

- `apps/web`: Next.js App Router process;
- `apps/backend`: one NestJS codebase with thin API and MCP entrypoint adapters over shared
  application modules;
- `apps/telegram`: the Telegram application with its own process, database and migrations.

The process-layout decision is recorded in
[`ADR 0001`](docs/adr/0001-one-backend-multiple-entrypoints.md).

The backend also owns the production Telegram Membership consumer. Authenticated Account requests
begin and confirm a short-lived `/start` link through the provider HTTP adapter; authenticated
evidence enters a durable inbox and updates `AccountRights`. Material and profile reads
continue to use only the local PostgreSQL projection and never call Telegram. The controlled
compatibility evidence is recorded in
[`docs/verification/telegram-membership-conformance.md`](docs/verification/telegram-membership-conformance.md).

## Start the development stack

A fresh clone needs Docker with Compose; host Node.js is not required for the primary path.

```bash
docker compose up --build
```

This starts PostgreSQL, one-shot migration and development seed jobs, Nest API, MCP and Next web.
The seed keeps its demonstration Materials unpublished; `pnpm local:stand` and `pnpm local:product`
show the real product view described in the
[local product view](docs/runbooks/local-stand-accounts.md#local-product-view). Open web at
<http://127.0.0.1:3000>, API health/OpenAPI at <http://127.0.0.1:3001/health> and
<http://127.0.0.1:3001/openapi>, and MCP at <http://127.0.0.1:3002/mcp>. Rebuild the affected
service after a source or dependency change, or use the host `pnpm dev*` commands for a faster
development loop.

## Commands

```bash
pnpm compose:up    # optional host-pnpm wrapper for detached full Compose
pnpm compose:smoke

pnpm dev          # web and API
pnpm dev:web
pnpm dev:api
pnpm dev:mcp
pnpm dev:video-deletions-worker

pnpm docs:check
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm check
pnpm check:full

```

`pnpm docs:check` validates links, anchors and `pnpm` scripts in agent documents,
this README, `REPOSITORIES.md` and runbooks, plus backticked paths with a directory in agent documents;
it also checks current Materials documentation invariants and rejects an em dash in lines added
under `apps/web` or `docs` since the merge base with `origin/main`. It needs no installed packages.
`pnpm install` points `core.hooksPath` to `.githooks` unless a value is already configured.
Its pre-commit hook checks staged files with Prettier, runs the documentation contracts when
Markdown or `package.json` is staged and rejects new em dashes in staged copy. Skip it once with
`git commit --no-verify`; CI runs the full checks.
`pnpm check` includes it as the first normal code/build/UI gate and does not require the shared
Compose database.
`pnpm check:full` additionally runs isolated real-PostgreSQL integration tests and the live local
stack smoke, which owns host ports 3000, 3001 and 3002;
[Repository verification](docs/runbooks/local-verification.md) describes its setup beside a running stand. Run
`bash scripts/doctor.sh` for a read-only Docker-only prerequisite and Compose-contract diagnosis.
It does not require host Node, pnpm or `.env`; `pnpm platform:doctor` is only a convenience alias for
an installed host toolchain.

Pull requests into `main` run four parallel application checks and the required aggregate
`CI Gate`. See the [continuous integration runbook](docs/runbooks/continuous-integration.md) for
the exact jobs, security boundary, diagnostics, cleanup and future release reuse contract.

See the [runtime configuration contract](docs/runbooks/runtime-configuration.md) for the typed
NestJS and Next.js configuration model, local `.env`, server-owned production env files and Docker
Compose precedence.

The API listens on `127.0.0.1:3001`, exposes `GET /health`, and serves OpenAPI
UI at `/openapi`.

Telegram Membership exposes authenticated Account link begin at
`POST /accounts/current/telegram-link`, confirmation/poll at
`POST /accounts/current/telegram-link/:linkRef/confirm`, and provider evidence ingress at
`POST /integrations/telegram/v1/membership-evidence`.

The stateless Streamable HTTP MCP resource server listens on `127.0.0.1:3002/mcp`. It accepts only
a short-lived Logto-compatible bearer token for an existing Account; every tool call independently
requires the current database-backed `materials:manage` permission. It supports Material and
Topic/Series authoring, including ordered composition and Preview through canonical ContentAccess.
See the [MCP authoring contract](docs/runbooks/local-host-fallback.md#mcp-authoring) for current
operations and the Series metadata boundary.
The local adapter does not provision Logto clients, service identities or production routing.
Content reaches production through the reviewed release with the owner's one-time sign-in; see
[Content production delivery](docs/runbooks/content-production-delivery.md).

## Compose smoke and shutdown

The smoke needs the published demonstration catalogue, so it runs in a disposable project with its own
volumes on the local ports. A running shared stand belongs to the owner or another session; ask the
owner before it is stopped.

Use the [guarded Compose smoke recipe](docs/runbooks/local-stand.md#guarded-compose-smoke).
It needs host Python 3 and Bash, and keeps one shared slot until shutdown. It needs no host Node.js or pnpm.

The smoke verifies web → API → PostgreSQL, OpenAPI, MCP protected-resource metadata, the
unauthenticated fail-closed boundary and the idempotent seeded Material. On the shared stand, normal shutdown preserves
the named PostgreSQL volume; `docker compose down --volumes` there
is an explicit destructive reset.

## Production delivery baseline

The versioned release pipeline freezes the main commit captured by the owner release command,
reuses trusted CI evidence and executes missing source checks under the
[release evidence policy](docs/agents/release-evidence.md). It builds that captured source even
after main advances, publishes public backend and web GHCR images, and records the next ordinal
`vN` in an immutable manifest plus versioned runtime bundle. Release consumers identify images and deployment files by digest, never by a moving
tag or a server checkout.

The manual production workflow queues deploy/rollback commands, rechecks the immutable release and
streams it through a forced `inside-deploy` SSH command. The host serializes operations, drains old
workers, runs forward migrations for deploy, proves readiness and read-only smoke, then records the
exact version/schema state before restoring public Caddy routes. Rollback is manual, changes no
database state and is available for 24 hours only with exact previous-image schema evidence.

```bash
pnpm compose:production:smoke
```

See the [production delivery runbook](docs/runbooks/production-delivery.md) for the topology,
release/deploy commands, manifest contract, runtime configuration, failure recovery and rollback
boundary.

For migrations, integration tests, manual database inspection and reset procedures, see the
[local development index](docs/runbooks/local-development.md). Version policy and current
compatibility holds are recorded in the
[dependency update policy](docs/runbooks/dependency-updates.md).
