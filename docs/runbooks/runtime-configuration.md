# Runtime configuration contract

Platform has two deployed environments: local development and production. `NODE_ENV=test` is a
process mode used by automated tests, not a deployed environment. CI will validate and build the
same application; it does not become another application environment.

Both applications expose one typed, immutable configuration object to application code:

- NestJS loads the optional repository `.env` through `@nestjs/config` outside test mode, validates
  the complete process environment with Zod, and provides one `PlatformConfig` through dependency
  injection. A script that needs the developer's environment loads that file explicitly instead.
- Next.js reads server-side runtime variables, validates one `WebRuntimeConfig` during Node.js
  server startup, and derives backend transport and Logto BFF configuration from it.

Application modules do not read variable names through `ConfigService` or `process.env`. Pure
parsers remain available for tests, migrations, seeds and command-line entrypoints. Invalid
production configuration stops a process before it can report ready.

## Sources and precedence

An already exported process or container variable wins over a value from an env file. Local
defaults apply only when `NODE_ENV` is `development` or `test`. Missing `NODE_ENV` is treated as
`production`, so a production process cannot silently start with local credentials or endpoints.

When NestJS composes the configuration itself, a test-mode process takes no env file. The
repository `.env` holds the settings of one machine, so a check assembled from it would confirm what
a developer keeps on disk instead of what the code does, and would turn red for anyone running an
isolated stack on their own ports. Tests declare the environment they rely on.

`NODE_ENV` is the only thing that separates the two, and the decision reads the exported process
environment before any file is loaded: exactly `test` takes no file, and every other value —
including an absent one, which is production — takes the repository `.env`. So a local run reads it
as before, and a `.env` that sets `NODE_ENV` still selects the mode it always did.

This governs the composed configuration only. A seed, migration, release or smoke script that wants
the developer's own stack asks for that file itself and keeps it in every mode, because it is the
one asking.

| Source | Tracked | Contains | Consumer |
| --- | --- | --- | --- |
| `.env.example` | yes | safe local values and override names | local development reference |
| `.env` | no | developer-specific local overrides | host processes and Compose host ports |
| `config/compose/local/*.env` | yes | safe container-only development values | local Compose services |
| `config/compose/production/*.env.example` | yes | production names and placeholders by owner | server setup reference |
| `/etc/inside/runtime/*.env` | no, server only | production values and secrets by owner | production Compose services |
| `/var/lib/inside/deployments/release-environments/*.env` | no, generated | manifest-selected release and source identity | production Compose services |

The server-owned production files are copied manually before the first start, kept outside Git and
restricted to `root:root` mode `0600`. `compose.env` configures only the stable Compose project,
network names and loopback ports. The deployment state machine derives exact image digests,
release ordinal and source SHA from the verified manifest and writes a separate generated env file.
`migrations.env`, `api.env`, `mcp.env`, `material-assets-worker.env`,
`profile-avatars-worker.env`, `video-deletions-worker.env`, `billing-worker.env`,
`notifications-worker.env` and `web.env` are passed only to their owning services. The
`rabbitmq/` directory holds broker TLS and definitions and is mounted only into the broker; its CA
certificate alone is also mounted into `notifications-worker`. PostgreSQL, Logto and Caddy configuration belong to the separate production
foundation. Deployment does not rewrite or print server-owned configuration and never adds secrets
to Git, images, manifests or journals.

Do not add `.env.development` or `.env.test`. Local defaults and explicit test fixtures keep those
modes deterministic. Do not bake application runtime secrets into a Docker image or pass them as
Docker build arguments.

## Docker Compose flow

Development uses `compose.yaml`. Docker Compose loads the optional root `.env` for host-level
`${VARIABLE}` interpolation and loads each container's checked-in values from
`config/compose/local/*.env` through `env_file`.

Production uses the server-owned Compose file explicitly while service-level `env_file` entries
load the remaining files:

```bash
docker compose \
  --env-file /etc/inside/runtime/compose.env \
  --file compose.production.yaml \
  config --quiet
```

Compose resolves project, network, exact digest and host-port interpolation before containers
start. NestJS and Next.js then validate the values loaded from their env files, including URL
protocols, secret lengths, port ranges, production-only HTTPS requirements and release identity.

The application Dockerfiles accept only `INSIDE_RELEASE_VERSION` and `INSIDE_SOURCE_SHA` as
non-secret artifact identity build arguments. Runtime must independently supply the same values as
`PLATFORM_RELEASE_VERSION` and `PLATFORM_SOURCE_SHA`; a mismatch stops startup. Next.js has no
`NEXT_PUBLIC_*` runtime configuration because those values would be frozen into browser assets
during the image build. The web process reads server-only values when its container starts.

The local production-web stand keeps API providers in `NODE_ENV=development`. Its API alone opts
into `PLATFORM_LOCAL_RELEASE_IDENTITY=image`: runtime release/source must match the readonly
identity baked into the shared backend development image. Both API and web receive the same
identity build arguments from the launcher's clean Git HEAD. Ordinary development/test identities
remain deterministic; production always retains immutable-image equality. The backend development
build writes its optional identity only when identity arguments are supplied; incomplete arguments
fail the build. This local input does not enable production providers or bypass their validation.

## Configuration ownership

| Group | Examples | Owner |
| --- | --- | --- |
| Release identity | `PLATFORM_RELEASE_VERSION`, `PLATFORM_SOURCE_SHA` | generated manifest environment and process startup validation |
| Local production-web API identity | `PLATFORM_LOCAL_RELEASE_IDENTITY=image` | local Compose overlay and shared runtime identity validation |
| API | `DATABASE_URL`, Logto verifier, Telegram, Object Storage and Kinescope values | `PlatformConfig` |
| Payment contour | `TBANK_PROVIDER_MODE`, `TBANK_CONFIG_JSON`, `TBANK_CA_FILE`, stand-only `TBANK_TEST_*` | `PlatformConfig.tbank` |
| MCP | database, MCP endpoint, Logto verifier, content access, Object Storage, Kinescope, communications, payment terminal and billing contact values | `PlatformConfig` and `McpConfig` |
| Material/Profile workers | database and Object Storage values | per-process `PlatformConfig` validation |
| Video deletion worker | database and Kinescope values | per-process `PlatformConfig` validation |
| Billing worker | database, payment terminal, billing contact and community values | per-process `PlatformConfig` validation and sale configuration at startup |
| Notifications worker | database, broker URL map and CA, reader origin, dispatch secret, billing contact and payment terminal for purchase email decryption | `PlatformConfig.notifications`, `PlatformConfig.notificationDelivery` and `PlatformConfig.tbank` |
| Web server/BFF | `BACKEND_BASE_URL`, Logto app and cookie values, `WEB_BASE_URL` | `WebRuntimeConfig` |
| Database foundation | PostgreSQL, Logto database and pgBackRest values | `config/production/foundation/` |
| Deployment transport | SSH host, restricted user/key and pinned host keys | protected GitHub Environment `Production` |

When introducing a variable, add it to the owning Zod schema, typed config object, focused parser
tests, relevant Compose service and tracked example. A variable required in production also goes
into the environment files that `scripts/production-compose-smoke.sh` writes itself instead of
reading the examples (`api.env`, `web.env`, `mcp.env` and the worker files); otherwise only the
`Production Compose` job fails, and its cause shows in the `compose-production-diagnostics-*`
artifact rather than in the job log. Do not make an unrelated worker require that group.

That rule covers runtime variables, the ones application code reads through a typed config. A
variable a tool reads while starting itself has no runtime owner and stays out of the typed config:
`PLAYWRIGHT_PORT`, `NAVIGATION_WEB_PORT`, `FAKE_BACKEND_PORT` and `CAPTURE_EVIDENCE` configure the
browser-check harness, and `HIDE_DEV_INDICATOR` configures the Next.js dev server through
`apps/web/next.config.ts`. Write it down where it is set — a Compose service file, a package
script — and keep it out of `.env.example` unless host processes are meant to set it.

Kinescope defaults to the deterministic `test` adapter only in development/test. Production
requires `KINESCOPE_PROVIDER_MODE=real`, distinct public and membership project IDs, a server-only
delete-capable API
and DRM callback credentials, separate webhook Basic credentials and a playback JWT secret. Never place any of
these values in `NEXT_PUBLIC_*`, Material JSON, screenshots, issue text or client logs. The two
integration routes are `/integrations/kinescope/v1/webhook` and
`/integrations/kinescope/v1/authorize`; expose them only through the approved HTTPS domain and copy
their exact provider-side settings during the credentialed acceptance run.

### Kinescope provider settings

These settings live in the Kinescope dashboard or API, not in Platform; changing them is an owner
action. Kinescope documents its controls in
[access restrictions](https://docs.kinescope.ru/zashita-kontenta/ogranichenie-dostupa-k-video/) and
the [authorization backend](https://docs.kinescope.ru/instrukcii-dlya-razrabotchikov/avtorizatsionnyy-bekend-dlya-kontrolya-dostupa-k-video/).

Platform uploads every recording to the membership project, which protects free and closed
lessons alike, so a lesson changes access without a new upload
([ADR 0041](../adr/0041-protected-recording-serves-any-access.md)). The public project keeps older
free recordings that play without a token.

| Setting | «Sachkov Inside» (public, older `free` recordings) | «Sachkov Inside Membership» (protected, every new recording) |
| --- | --- | --- |
| Кто может смотреть | Все | Все; the authorization backend decides |
| Где можно показывать плеер | На указанных доменах: `sachkov.dev`, `*.sachkov.dev`, plus `127.0.0.1` while the owner reviews on the stand | На указанных доменах: `sachkov.dev`, `*.sachkov.dev`, plus `127.0.0.1` while the owner previews on the stand (step 6) |
| Authorization backend | none; set it per project, never for the whole workspace | `https://sachkov.dev/integrations/kinescope/v1/authorize`, Basic `KINESCOPE_CALLBACK_USERNAME`/`_PASSWORD` from the production `api.env`, `strict: true` |

The webhook belongs to the workspace: `https://sachkov.dev/integrations/kinescope/v1/webhook` with
Basic `KINESCOPE_WEBHOOK_USERNAME`/`_PASSWORD` and the `media.update.status` event. Caddy serves both
routes on `sachkov.dev` and `inside.sachkov.dev`. A private Kinescope link bypasses the domain list,
so share none for course video. Kinescope calls the authorization backend when the player requests a
DRM licence; confirm in the dashboard that the membership project encrypts its video, otherwise
the backend is never asked.

Switch them on in this order, checking a free and a closed lesson on `https://sachkov.dev` (as a
member and as a guest) after each step, so production playback never breaks. Start only once
production runs a release with ADR 0041, which gives a token to every viewer of a protected
recording; an earlier release sends a guest of a free lesson no token, and step 4 would lock it.

1. Encryption of the membership project (dashboard, project settings, Super plan). Kinescope turns it
   off only through support, and without it the backend is never asked.
2. Webhook. It only speeds up readiness; the API poll stays authoritative.
3. Domain lists on both projects, with every production host listed before the mode becomes
   «На указанных доменах». Apply them to existing videos as well.
4. Membership authorization backend with `strict: false`. A member plays a closed lesson and a
   guest is refused (Platform answers `403`); a guest plays a free lesson whose recording is in this
   project (`200`). Read the API log for `/integrations/kinescope/v1/authorize`.
5. Switch it to `strict: true`, so a timeout or error also refuses playback, and repeat the check.

6. Optional, with the owner's consent (#1808): the stand's preview key. Add the line printed by
   `pnpm stand:kinescope preview-key` (`KINESCOPE_STAND_PREVIEW_PUBLIC_KEY`, the public half only) to
   `api.env` and restart `api`, and add `127.0.0.1` to the membership project's domain list, so the
   owner's stand can still preview and read protected recordings. Production refuses to start with the
   private half. Remove the line and restart `api` to revoke it, and take `127.0.0.1` off the list
   ([stand runbook](local-stand-kinescope.md#preview-after-protection-1808)).

Rollback is the reverse step: `strict: false`, or remove the backend, or return the domain mode to
«Везде». The [local stand](local-stand-kinescope.md) plays only while its origin is on the
project's domain list, and recordings of the membership project after step 4 only with step 6, in
its author preview and in the reader of an Account with `materials:manage`.

The bank contour follows the same shape. `TBANK_PROVIDER_MODE` is `real` by default everywhere and
selects the terminal from `TBANK_CONFIG_JSON`; `test` replaces it with the local stand double
described in the [local development runbook](local-acceptance-sale.md#purchase-and-recovery)
and refuses to read a terminal beside it. Only the `local` contour accepts addresses without HTTPS,
production mode rejects that contour outright, and
`scripts/production-runtime-contract.test.mjs` keeps the stand services and their variables out of
the production Compose and its environment templates. `BILLING_CONTACT_SMTP_LOCAL_CAPTURE=true`
declares the stand's mail interceptor in the same way and is rejected in production mode.

Real DEMO and production terminals share the fixed API endpoint and exact HTTPS hosted-form
origins in [`tbank-config.ts`](../../apps/backend/src/config/tbank-config.ts). The policy includes
`https://pay.tbank-online.com`, returned by the bank's original Init response during #1358 DEMO
acceptance and verified in the authenticated matching bank order (#1407). It also includes the exact origin
`https://pay.linksecurepayment.com` observed in production Init responses on 24 November 2026. Userinfo, fragments,
non-HTTPS URLs, alternate ports and other hosts remain rejected. The local double keeps only its
own configured origin. A hosted-form URL is opaque: keep the bank's original URL rather than
constructing it from `PaymentId` or changing its host.

`recurringCardConfirmed` and `cardOnlyHostedConfirmed` are required booleans of the terminal. What
they gate, the catalog and startup refusals and the production terminal values are owned by the
[production release runbook](production-release.md#payment-contour).

`PUBLIC_SITE_ORIGIN` is the bare origin where the published legal editions are readable, such as
`https://sachkov.dev`. The consent catalogue appends `/legal/<document>` to it and stores the
resulting address with every accepted consent, so a trailing path, query, fragment or credentials
fail startup. It is required in production; local runs default to `http://127.0.0.1:3000`. Changing
it does not rewrite the addresses already stored with earlier consents.

`MEMBERSHIP_SUPPORT_URL` is an optional backend-owned HTTP(S) destination for Account conflict and
unsafe Telegram-link recovery. Leave it empty when no approved support channel exists: Account then
shows owner-handoff copy without rendering a broken link. It is presentation configuration only;
it never changes link uniqueness, recovery policy or `ContentAccess`. Platform has no external
Membership acquisition setting: purchase starts inside Platform (#529, #540).

## Optional Telegram communications

API and MCP share the opt-in communications configuration and author permission contract in
[Platform communications integration](../integrations/communications-v1.md#configuration-and-owner-bootstrap).
All four settings are absent by default; partial configuration fails startup. Configure service
credentials only in the owning private runtime environment files.

## Optional community discussions

The author MCP uses the opt-in pair in [Community discussions integration](../integrations/community-discussions-v1.md#configuration).
Keep both absent until owner activation. Partial configuration fails startup; each Telegram direction requires a separate secret.

## Optional community entitlements

The Platform producer of the shared community right is opt-in. Its three settings and the dispatch
callback contract are described in
[Community entitlements](../integrations/community-entitlements-v1.md#configuration). They are
absent by default; without them `billing-worker` registers no community pass and the dispatch
endpoint answers `401`. Each Telegram direction keeps its own credential and startup rejects a
reused secret. Configure them only in the owning private runtime environment files.

## Domain Material formats

Materials defines exactly `video` (Видео), `guide` (Гайд), and `note` (Заметка).
The authoring `formatId` field contains this domain code, not a UUID. A draft may store
null; publishing requires a format. Authoring references are available on an empty
production database without running the development seed.

Migration `0035_domain_material_formats` converts existing UUID references to their
codes in both current and published Materials, maps legacy `text` to `note`, refreshes
public search metadata, and removes `materials.formats`. Referenced legacy formats
with other slugs stop the migration transaction and require an explicit conversion
before retry. Unused dictionary entries are removed with the dictionary. Database
CHECK constraints reject values outside the domain. The old application is incompatible
with the new schema; use the normal release recovery procedure, not an old image on
the migrated database.

## Kinescope upload authorization

The production Kinescope token needs both the existing API permissions and an `upload` scope
with `read`, `write`, and `delete` permissions limited to the configured public and Membership
projects. Project entity restrictions also affect video lookup: a write-only entity grant can
initialize and transfer a video while its direct API lookup returns 403, even though the project
and video list are readable. Verify both upload authorization and direct lookup of the same
agreed video. API read success alone does not prove upload authorization: the uploader rejects
an API-only token with HTTP 401.

An explicit uploader 401/403 records a `rejected` upload attempt and returns
`upload_not_authorized`. The same idempotency key replays that rejection; after the credential is
repaired, the browser starts a new attempt. Network errors and ambiguous provider responses retain
an unresolved attempt and return `upload_outcome_unknown`; check the provider before recovery.
Never reset such attempts merely because the browser offers a retry.

## Notifications transport

The optional `PlatformConfig.notifications` group belongs to `notifications-worker`. Its URL map,
CA, prefetch and quarantine limits are defined in the [transport runbook](notification-transport.md).
The local Compose env file uses disposable scoped principals; the production broker, its principals
and definitions are set up by the [production release runbook](production-release.md#broker).
`NOTIFICATIONS_TELEGRAM_SECRET` authenticates the public dispatch authorization and must differ from
every other Telegram secret; startup rejects a reused one.

For lesson feedback delivery, set `LESSON_FEEDBACK_RECIPIENT_ACCOUNT_ID` to the same Platform
Account UUID in `api.env` and `notifications-worker.env`. Use the owner's Account with a confirmed
link and a reachable private chat in the existing Telegram bot. Leave the variable unset until
the owner authorizes activation and the running Telegram worker supports `lesson_feedback_submitted`.
Delivery is attempted for up to seven days from submission. Changing the
recipient supersedes messages already queued for the previous Account. Disabling the variable
pauses production submissions, new queueing and dispatch authorization. The review remains stored in Platform.

## Bank certificate chain

The T-Bank payment API presents a chain that ends at the Ministry of Digital Development root
"Russian Trusted Root CA". That root is absent from the Node bundle and from the
`node:26.13.1-alpine3.24` image, so every bank call fails certificate verification without it.

That chain belongs to the real contour only; the local double speaks plain HTTP inside the stand and
needs no root. The repository keeps the root at `infra/tls/russian-trusted-root-ca.pem`.
`TBANK_CA_FILE` names the file to trust and is parsed into `PlatformConfig.tbank.caFile`; the backend images set it to their
own copy. The root is attached to the bank client alone, so no other outbound connection — mail,
object storage, Telegram, broker — gains that trust, and certificate and hostname verification stay
on. A host or runtime that calls the bank outside these images sets the same variable. Without it
bank calls fail on certificate verification rather than falling back to an unverified connection.

The bank client trusts this root and nothing else: the configured file replaces the default store
for that client instead of extending it. Bank calls therefore stop if the bank moves to a chain this
root does not sign, which is the intended failure — replace the pinned file rather than widen trust.
`billing-bank-contract.test.ts` asserts the fingerprint below against the committed file, so
replacing the root without updating this runbook fails the build.

The pinned root was compared with the chain the bank serves and matches: SHA-256
`D2:6D:2D:02:31:B7:C3:9F:92:CC:73:85:12:BA:54:10:35:19:E4:40:5D:68:B5:BD:70:3E:97:88:CA:8E:CF:31`.
Verified terminal and cash-register capabilities are recorded in
[issue-402 terminal capability](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/verification/issue-402-tbank-terminal-capability.md).

## Retired commerce configuration

Tribute ingress, its keys and signature configuration have been removed. The Billing worker has
no Tribute, renewal or saved-card jobs. `TBANK_CONFIG_JSON` contains only the direct-payment
terminal and receipt configuration; `recurringCardConfirmed`, `cardOnlyHostedConfirmed` and
`cardBinding` are no longer accepted. Before a separately authorized deployment, remove those
retired fields from the runtime files while preserving the terminal identity and encryption key
needed for already sent operations and historical Order Email. See
[local Product purchase acceptance](local-acceptance-sale.md) for the retained recovery behavior.

## Participant learning MCP

The existing MCP process serves the author endpoint at `MCP_SERVER_URL` and a separate participant
endpoint at `<MCP_SERVER_URL>/learning`; no additional process or credential is created (#782). The
participant endpoint reads, and since #946 its only write is the learner's own Product Task
submission. Each endpoint publishes its own OAuth protected-resource metadata. The learning route uses
the existing Logto token verifier and Account resolution; published content authorization still
belongs to ContentAccess. Accepted learner token audiences and the local Codex profile are described
in [Learner practice review](learning-practice-review.md#local-course-acceptance). Local checks do
not certify other native clients or a production route deployment.

`pnpm mcp:generate` and `pnpm mcp:check` cover both generated tool-name snapshots. The public edge
routes are listed in the [public route table](production-release.md#public-api-routes). Releasing
them and configuring the production native OAuth client remain explicitly approved release steps;
the local HTTP endpoint and tests need no production data or published course. A successful material
read returns one complete structured body; a client response/context limit must be reported as an
incomplete client read, not converted into a successful course check.

Legacy Practice execution (#785) is removed in #1712: neither `learning_practice_read` nor
`/authoring/import/practices` is registered. Current import/release/native consumers use Product Tasks.
Authorized `POST /authoring/history/practice-receipts` and
`POST /authoring/history/material-receipts` only read exact existing actor/key/request receipts.
They do not validate or execute new legacy commands. Migration0111 keeps source-bound Practice
provenance and dispositions;0113 moves definitions to historical storage and retains Sourcev1
records. Current authoring uses contract2 and Sourcev2 without `showInFeed`; the original package,
receipt and migration evidence remains intact. Author and learner permissions remain separate.

Product Tasks expose five tools, including `learning_task_review_update`, and the `review_task`
prompt on that endpoint, plus two
`materials:manage` import API operations under `/authoring/import/tasks`. Migration `0079-product-tasks`
creates the `product_tasks` schema. `PRODUCT_TASK_SUBMISSIONS_ENABLED` (`true` or `false`) turns
submission on, for the MCP tool and for the task page form of the API (#947): it defaults to `true`
in development and test and to `false` in production, where only the owner's published data policy
v4 allows enabling it. Migration `0080-product-task-placement-and-form` adds the task's place after a
Material and the form's text report. The procedure is in
[learner practice review](learning-practice-review.md#product-tasks-and-review-protocol-v3-946).

The participant setup and bounded native verification live in [learner practice review](learning-practice-review.md).
