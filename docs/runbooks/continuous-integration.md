# Continuous integration

Platform pull requests into `main` are protected by `.github/workflows/ci.yml`. The workflow has
read-only repository access, does not read repository or environment secrets and runs only on
GitHub-hosted `ubuntu-24.04` runners. A new commit cancels an older first attempt for the same pull
request. Reruns use a separate concurrency group identified by their run ID: an old rerun cannot
cancel a newer first attempt. A new commit also leaves an already running rerun in its own group.
The same workflow runs for the `main` merge queue (`merge_group`).

The workflow is also callable through `workflow_call`. Both ordinal release workflows (`release.yml` and `telegram-release.yml`) invoke this
same contract with its captured, exact source SHA and only missing coverage IDs before publishing images. Trusted source/tree-bound evidence supplies reused coverage. Every checkout in the
reusable path uses that SHA, so a moving branch cannot change the candidate during CI. Direct
pushes do not start application CI; the protected `main` branch accepts changes only through the
merge queue with a successful `CI Gate`.

## Documentation evidence in the merge queue

Only an ordinary-prose plan consisting of `docs` supports PR-to-queue reuse (#2266, Home22 plan3.6).
`scripts/ci-docs-run.mjs` runs inside the required Documentation contracts job, after the existing
fresh setup. Only this job requests `actions: read` alongside `contents: read`; the two reusable
release callers forward that read permission to CI without granting review, publication or mutation
rights. It either verifies completed evidence or executes all three existing `docs:check`
programs. Security, Coverage plan and CI Gate always execute. Gate dependencies, coverage
selection, branch protection and every application stage are unchanged. A targeted PR subset
cannot supply missing full-Platform queue coverage. Release evidence keeps its existing trusted
events and selector.

The producer accepts only the current three dependency-free documentation programs and their
pinned local imports. For this version it archives the tracked source into an owned temporary
directory, canonicalizes its path before calling their CLI entrypoints, executes those same programs and supplies the captured comparison base explicitly to
the added-line check. This prevents generated or untracked files from changing the tested inputs.
The archive is removed on success, failure or interruption. A changed documentation program or
command is unsupported until its contract is deliberately revised; it runs ordinary `pnpm docs:check`
and cannot donate evidence. Other local use of `pnpm docs:check` is unchanged.

Both executions capture the whole Git tree, actual checkout SHA, comparison base and exact checked
diff, plus a producer digest covering every tracked non-prose input. That digest must equal the
approved `origin/main` closure. Workflow/action revisions, lockfile, package commands, toolchain,
service configuration, scripts and runtime Markdown therefore remain significant. Prose cannot
change executable producer code. The environment identity binds the actual Node and Git binaries,
Node/Git/kernel versions, hosted Ubuntu image revision, architecture, relevant process environment
and Git configuration. Checkout's HTTP authorization header is excluded because these local Git
operations perform no network access. Only a complete GitHub-hosted Linux x64 environment with
the pinned Node version can donate or consume evidence. A different image or other fingerprint
runs the checks again.

The lookup reads at most ten successful PR workflow runs, forty provider responses and sixty
seconds, with per-command time/output bounds. It reads no logs and writes no provider checks.
A donor must be a completed successful same-repository `ci.yml` PR into `main`, no older than
24 hours, with the same tree at both the provider head and actual synthetic checkout. Its checkout
parents must be the captured base and provider PR head. The producer closure, environment,
comparison base/diff and required coverage must match the consumer. Matching commit SHA alone
is insufficient; different synthetic commit SHAs are allowed when all these inputs match.

The attempt-specific provider jobs for Documentation contracts, Coverage plan, Security and CI Gate
must each be uniquely present and successful. Two nonexpired, bounded artifacts
(`ci-docs-evidence-<attempt>` and `ci-source-evidence-<attempt>`) must belong to that run/head and
have creation times inside their producing jobs. Their downloaded ZIP SHA-256 must match the
provider digest. JSON is parsed as data; downloaded content is never executed. The source receipt
must independently show selected and successful coverage exactly `docs`. The provider's current
attempt is rechecked after observation. Receipts produced by reuse cannot donate again.

Any missing, old-format, partial, pending, cancelled, failed, expired, oversized or inconsistent
evidence, API failure or observation budget exhaustion returns to ordinary execution. No skipped
or unavailable check becomes a pass. The docs artifact and job summary record the decision,
source run/attempt/job/artifact IDs, tree, lookup time and executed-check time. The donor's measured
check duration is reported separately; it is not a claim of net time saved, since setup and lookup
still cost time. Existing queue source evidence retains the required completed docs job.

This first supported path deliberately excludes application matrices, contracts and security.
Historical PR2256/2257 and their queues used different trees, and old source artifacts lacked an
environment identity. Docker/browser/service inputs and event-specific image smoke also prevent
safe broad reuse from those receipts. Such stages execute normally. Expanding reuse requires a
separate measured contract for their actual environment and complete required coverage.

## Wait for pull request CI

Wait for the current head of a pull request with one command instead of repeated `gh run` calls:

```bash
pnpm ci:wait --repo sachkov-inside/platform --pr <number> --timeout-seconds 1200
```

The command reads the pull request's current head SHA, waits within the same budget for that
head's Application CI `pull_request` run of this pull request, and binds its run ID and latest
attempt. It then observes
that exact run as described in [Observe one exact CI run](#observe-one-exact-ci-run). Pass
`--sha <full-sha>` to require that head; a different current head returns `identity-mismatch`.
A later push does not change the observed identity; the JSON result names the observed `sha`.
A head whose run does not appear before the deadline returns `missing-run`.
On `failure` the command prints each failed job name and the last 60 lines of its log to stderr.
For a merge-queue candidate or a release run, use the exact `--run-id` form.

## Coverage selection

`scripts/ci-coverage-plan.mjs` owns path categories, application coverage, command IDs and provider job names. CI, recovery contract checks and release evidence use that authority. The planner checks the complete
Git diff with full history: PR merge-base to head, queue base to candidate. `--no-renames -z` includes
both sides of a rename and does not truncate the file list. Missing source comparisons fail;
an empty change set conservatively selects both applications. Agent labels never select coverage.
Every PR push, including a draft, receives its affected plan.
The planner exports a SHA-256 digest of the exact complete plan serialization. The gate independently
recomputes that plan and requires the same digest before validating every job result. Its environment
contains only that fixed-size digest and the explicit result of every declared dependency, never
the complete plan or nested job outputs. Large changed-file lists therefore retain full coverage
without exceeding the runner's per-environment-string process limit.

| Input category | Explicit paths | PR | Merge queue |
|---|---|---|---|
| Ordinary prose | Markdown under `docs/research`, `evidence`, `adr`, `runbooks`, `verification`, `specifications`; root `README.md` | `docs` | `docs` |
| Instructions/tooling | root `AGENTS`, `CODING_STANDARDS`, `REPOSITORIES`, `GLOSSARY`; `docs/agents`, `.agents`, `.claude`, other `.github` paths; named `scripts/ci-coverage-*`, `ci-workflow-contract`, `ci-gate-recovery` modules/tests | `docs`, `contracts` | same |
| Web | everything under `apps/web`, including runtime Markdown | `static`, `unit`, `ui`, `web-e2e` | full Platform |
| Backend | everything under `apps/backend`, including runtime Markdown | `static`, `unit`, `integration`, `integration-serial` | full Platform |
| Telegram | everything under `apps/telegram`, including runtime Markdown | `static`, `unit`, `telegram` | same complete Telegram coverage |
| Shared | `packages`, `docs/legal`, `docs/product`, `docs/contracts`, `infra`, `tools`, `.github/actions`, `.github/workflows`, executable `scripts/ci-coverage-plan.mjs` and `ci-coverage-run.mjs` | both applications | both applications |
| Unknown | every unclassified path, including root dependencies/configuration and other scripts | both applications | both applications |

A mixed change takes the union and normalizes its execution plan through the planner's
`coverageSupersets` authority: `static` includes `pnpm docs:check`, so the focused `docs` job is
excluded when Static runs; `unit` includes `pnpm test:tooling` and the root `pnpm test:contracts`
through `pnpm check:contracts`, so focused `contracts` is excluded when Unit runs. Standalone prose
and instruction plans keep their focused jobs. Contract tests bind these exclusions to the actual
package commands; changing that command coverage requires updating the exclusion rule. Shared and unknown changes conservatively
receive full coverage even on PRs. Full Platform means `static`, `unit`, `ui`, `web-e2e`,
`integration`, `integration-serial`, `compose-development`, `compose-production`, `fullstack`.
The shared aggregate static/unit commands also examine other applications; they remain unchanged.
Ordinary prose still requires agent review: `docs` validates documentation contracts, not every prose claim.

The plan explicitly partitions all IDs into required and excluded coverage. `CI Gate` always runs,
recomputes the plan from the checkout/change set, requires a successful planner, and validates each
required result as successful and each excluded job as skipped. Missing, failed or cancelled required
checks fail the gate. Documentation-only success claims no application test success. The stable
**CI Gate** check remains the ruleset boundary.

`workflow_call` accepts `source_sha` and optional `coverage_json`, a JSON array of missing check IDs.
The planner verifies the checkout equals the captured 40-character source SHA. Absent coverage means complete coverage with superseded focused jobs excluded; explicit missing
IDs receive the same normalization. An empty array means all release checks were already proved.
Unknown or duplicate IDs fail. The gate records `ci-source-evidence/source-evidence.json` in
`ci-source-evidence-<run_attempt>`: actual checkout SHA/tree, repository, run/attempt/event, selected successful
coverage and explicit exclusions. Whole-tree identity is the conservative significant-input boundary;
release evidence selection also verifies provider provenance. An artifact or green summary alone
cannot establish trust or correspondence between different SHAs.

## Available checks

`pnpm check` is the local aggregate of four stages. Static coverage includes the [quality checks](quality-checks.md).
The independent security job is required for every candidate, including prose-only changes; it is
not an optional path-selected coverage ID. CI runs independent work in parallel;
`unit`, `web-e2e`, `integration`, `compose-production` and `fullstack` retain stable aggregate jobs. Each aggregate
requires every selected matrix member to succeed, including during reusable release gap checks.
A failed, cancelled or skipped selected member fails its aggregate. Coverage selection, required
commands, permissions and source/tree/attempt evidence bindings are unchanged.

| Job | Repository command or proof |
|---|---|
| `docs` | `pnpm docs:check`: document references, Materials documentation markers and new em dashes in `apps/web` and `docs` |
| `contracts` | `pnpm test:tooling && pnpm test:contracts`: repository-owned tooling/workflow and root release/deploy process contracts |
| `fullstack` | Stable aggregate over desktop/mobile `fullstack-browser` matrix jobs; each runs `pnpm smoke:fullstack` with isolated infrastructure and unconditional Compose cleanup |
| `static` | `pnpm check:static`: documentation contract, Prettier formatting, workspace packages and Prisma client, OpenAPI drift, lint, typecheck, guardrails |
| `unit` | Three isolated `unit-checks` parts run `pnpm check:unit:tooling`, `pnpm check:unit:modules` and `pnpm check:contracts`. Together these execute the complete local `pnpm check:unit` sequence |
| `ui` | `pnpm check:ui`: browser-engine checks (Chromium and WebKit), Storybook tests and the Storybook build |
| `web-e2e` | Two isolated `web-e2e-browser` profiles run `pnpm check:web-e2e --project=<profile>`. Each builds once, checks prerendered/standalone output, then runs its complete e2e and navigation profile on that build. Local execution without arguments retains both profiles |
| `telegram` | `pnpm --filter @inside/telegram check:full` с изолированными PostgreSQL 18.7 и RabbitMQ, synthetic non-guest user |
| `integration` | Three isolated `integration-checks` parts: production SQL and restore cleanup contracts plus `pnpm test:integration:parallel`; `pnpm smoke:enrollments`; `pnpm smoke:buyer-journey`. Each owns its data and processes. Failed parts upload their own browser results and `next dev` log |
| `integration-serial` | `pnpm test:integration:serial`: RabbitMQ, SIGKILL crash and worker-process files, one file at a time |
| `compose-development` | profile config/build, live smoke, restart persistence and clean shutdown |
| `compose-production` | Requires both isolated cold/cache runtime proofs and the reusable native foundation recovery workflow. Recovery runs for foundation/toolchain changes; release calls without a path comparison run the complete proof |

`.github/actions/setup-platform` owns the shared setup: the checked official Docker Compose plugin,
pinned pnpm and Node.js, the frozen
install and, on request, Playwright browser engines restored from a cache keyed by the exact
Playwright version and browser set. `setup-node` caches the pnpm package store. A separate exact-key cache retains
pnpm's registry metadata and policy-bound lockfile verification records; pnpm itself checks whether
a cached verdict still matches the lockfile and active policies. Its key binds the lockfile,
workspace policy, root manifest (including pnpm version), npm configuration, Node pin and setup
action. Dependency installation runs under GNU `timeout` with a four-minute deadline and ten-second
forced-shutdown grace: pnpm's request timeout bounds
inactivity and cannot stop a response that keeps trickling bytes (#1763). A deadline failure fails
the job; it neither skips dependency policies nor starts tests with a partial installation.

A run reads caches of its own ref and of `main`, and Application CI itself runs only for pull
requests and the merge queue. Only runs on `main` therefore save both Playwright caches; pull
requests and every merge-queue ref only restore them (#2184). `.github/workflows/browser-cache.yml`
fills them on `main` for each browser set that `ci.yml` requests: after a push that changes the
lockfile, the setup action or that workflow, every Monday, and on manual dispatch.
`release.yml` and `telegram-release.yml` also save them when they call Application CI on `main`.
A pull request that updates Playwright and its merge-queue run install the browsers without a
cache; the next `main` run saves the new version.
The system packages for those engines come from a second cache of `.deb` files keyed by browsers,
Playwright version and runner image, because the Ubuntu mirror can stall long enough to cancel the
job (#827). After a runner image update pull requests restore the previous entry and download only
the changed packages until the next run on `main` saves a new one.

The archive cache does not skip apt index updates. `scripts/install-playwright-ci.sh` bounds
index and archive downloads to 180 seconds per attempt. Playwright's Linux dry run supplies the
direct packages for the requested engines. Both attempts use APT download-only mode. Once all
archives are available, a single foreground APT install uses the cache with downloads disabled.
The workflow job deadline bounds this transaction. A transaction failure ends setup before browser
downloads. In #2455 the earlier per-attempt deadline covered package configuration too, and the
second attempt encountered interrupted dpkg state. Each APT invocation receives a temporary copy of the APT source lists through `APT_CONFIG`.
Only the exact Microsoft Ubuntu 24.04 `prod` feed observed returning HTTP429 in #2431 is omitted
from that copy; other hosts, suites, options and signing keys stay. Top-level settings avoid moving
empty `Binary::apt-get` parent values over APT's normal `Dir` and `Dir::Etc` defaults (#2442).
`APT_CONFIG` is read before system fragments/main; a later override takes precedence, so check
these inputs when the runner configuration changes. Scoped list cleanup is disabled, so another
APT consumer retains its original sources and cached indexes. Dpkg state, locks and signature
verification are unchanged. The copy is removed on exit, including failed installation.
HTTP and HTTPS connection and data waits time out after 15 seconds and retry once; index errors fail
the installation. After a failed first acquisition attempt the script replaces the Azure Ubuntu mirror and
the exact `us-east-2.ec2.archive.ubuntu.com` host observed in #2411 with
`https://archive.ubuntu.com` and retries once. On that retry a direct HTTP source at
`http://security.ubuntu.com/ubuntu` serving `noble-security` also uses the official HTTPS archive.
The suite, components and signing key stay the same. The normal first attempt and the runner’s
global sources keep their original addresses (#2473). In #2411 the previous
Azure-only fallback reached the same HTTP EC2 host twice; the package-transfer delay remains
unexplained. This also replaces the original HTTP scheme:
the previous fallback preserved HTTP on the highest-priority mirror despite an existing HTTPS
entry on the runner. In #1107 that HTTP source waited until the deadline; the log does not
establish the provider's internal network failure cause. A failed second attempt fails the job before browser
downloads. The replacement covers `.list`, deb822 `.sources` and the GitHub runner's
copy of `/etc/apt/apt-mirrors.txt`, preserving mirror priorities. The same script installs browsers for Production access pass and the manual full-stack
smoke; production deployment commands and access-pass requests keep their existing contracts.

Automated telemetry resource-budget measurements and their CI/release gates were removed by #1430.
Functional telemetry checks remain in application suites. Historical failures, including #1386 and
the bounded #1408/v36 exclusion, remain evidence; removal does not repair their causes or stop production telemetry.

Production Compose runs cold and admitted-cache proofs concurrently on separate disposable runners.
The cache part runs `scripts/production-cache-smoke-ci.sh`: preparation reads the checked-in Compose
model with synthetic interpolation values, empty owned env-file stand-ins and environment-file
resolution disabled, validates and pulls only its digest-pinned broker and edge inputs, and builds four distinct owned backend v1/v2, Web v1 and foundation image IDs
from the checked-out Source. It then runs the unchanged runtime assertions with
`PRODUCTION_SMOKE_CACHE_ONLY=1`. After admission the pinned broker and edge must already be present. Separate Actions log groups measure
preparation and runtime; after admission the smoke uses `--no-build` and `--pull never`. The script
attempts to remove its own tags and override. Diagnostic failures preserve the smoke result. Cleanup failures preserve an existing failure and
turn an otherwise successful smoke into failure. Snapshots record the original smoke status
separately from cleanup status. Neither diagnostics nor cleanup authorize a retry.

Before image preparation, the cache script initializes its artifact directory and captures bounded
host diagnostics. `preparation-before.json` and `preparation-after.json` record run, attempt, Source,
phase and original exit status. The fixed command list captures Docker/buildx versions, selected
Docker server properties, service names/PID/restart state, memory/cgroup/disk/inode facts, Docker/containerd
journals and kernel OOM messages. Kernel journal reads use the supported `journalctl -k` option.
Journal reads use noninteractive `sudo -n`, ten-minute windows and at most 200 entries. Each observation command has a 1.5-second budget, supervised process-tree cleanup and
65,536 retained output characters. Capture status, timeout and truncation remain explicit.
Owned-tag cleanup uses a separate 30-second budget because healthy image removal can exceed the
observation budget. Cleanup retains the same supervised process-tree cleanup and failure handling.
Cleanup stderr joins the after snapshot. Every cache job attempts to upload only these two snapshots as
`cache-preparation-observations-<attempt>`, with seven-day retention, even when the proof succeeds.
Inspect this artifact to verify which observations the real runner permits; a successful build alone
does not verify capture availability. Interrupted jobs can leave partial snapshots or no artifact.
The existing failure artifact uploader also covers preparation.

The cgroup subprocess reads `/proc/self/cgroup` to select the collector's current process group,
not Docker's daemon group. It reports the version, selected group, cgroup type and controllers.
A v1 memory-controller membership takes precedence on a hybrid host. The reader uses only the
standard `/sys/fs/cgroup` v2 mount or `/sys/fs/cgroup/memory` v1 mount; other layouts remain
unavailable. Group paths cannot traverse outside the mount or follow a symlink to another location.
The fixed allowlist reads v2 `memory.max`, `memory.current`, `memory.events`, or v1
`memory.limit_in_bytes`, `memory.usage_in_bytes`, `memory.failcnt`, `memory.oom_control`.
Each file retains at most 4,096 bytes and reports availability and truncation. Missing files and read
errors remain explicit. V2 root memory controls are `not-applicable-root`, because those interfaces
exist only in non-root groups. These observations do not establish Docker's memory limit or an OOM.

The collector reads no environment dumps, process arguments, container/image inspection or auth files.
It redacts lines containing URLs, credential keys or recognized token forms before persistence and
masks long token-like values. This conservative filter can remove useful journal lines. Captures do
not establish a provider failure or change mandatory checks; unavailable journals leave the cause unknown.

The backend image compiles from a release-independent source stage. Development identity and
production identity belong to separate descendant stages. Changing release/source identity therefore
reuses compilation while still producing distinct immutable final images with their own identity files.
Both cold and admitted-cache runtime proofs remain complete; their output includes
`production-smoke-timing` records for preparation, startup, route checks, health transitions and worker handoff.
Production health intervals and failure thresholds remain unchanged, including their observation cost.

Root process-ownership contracts run at most four isolated command trees concurrently within their file.
Each case retains its own temporary workspace, supervisor and dynamic listening port.
The readiness-publication tests remain sequential because they patch shared filesystem methods.
The outer root contract runner still admits two files; production TERM/KILL grace periods and all signal cases remain intact.

### Full-stack browser execution

The desktop and mobile profiles each run two Playwright shards on separate disposable GitHub runners.
All four profile/shard combinations are required. Each runner owns its PostgreSQL, object storage,
identities and application processes. Each shard retains one Playwright worker because scenarios
mutate shared account and catalogue fixtures. Sharding partitions the existing test files without
filtering scenarios. The stable `Full-stack smoke` job succeeds only after all four members succeed;
CI Gate and release evidence retain that identity. A failed, cancelled or skipped selected member
fails the aggregate. All members finish independently to retain failure diagnostics.
Path-based coverage selection remains unchanged; this matrix does not add full-stack checks to ordinary Web-only PRs.

`FULLSTACK_TEST_PROJECT` selects exactly `desktop-chromium` or `mobile-chromium` before fixture preparation.
`FULLSTACK_TEST_SHARD` optionally selects exactly `1/2` or `2/2`; invalid values fail before fixture
preparation. Absent selectors retain both complete profiles locally and in the manual smoke workflow.
`FULLSTACK_TEST_GREP` remains an investigation filter; Application CI sets no scenario filter.
Full-stack output includes `fullstack-timing` JSON records for commands, startup, fixtures, browser execution and cleanup.
Compare successful attempts by profile, shard and source; startup duplication increases runner
minutes while concurrent shards shorten elapsed time. More matrix members can increase runner
queue time, so compare elapsed time and total runner time before adding further shards.
Runner availability and the Production Compose job can still determine total CI duration.

The material-authoring suite retains upload, replacement, authorization, accessibility and publication assertions.
It no longer waits for the removed profile-onboarding dialog.
Historical whole-page captures in authoring, enrollment and the buyer journey require `CAPTURE_EVIDENCE=1`;
failure screenshots and traces remain automatic.
The existing buyer journey also checks URL-based payment return after clearing browser storage and after reload,
replayed bank notifications without additional purchase or changed access terms, and another account's denied access.
These checks use the synthetic sign-in provider and local bank double; they do not prove real bank charges or email delivery.

### Local contract tests

`pnpm check:contracts` owns local process and adapter contracts, separately from unit/module
selection. The existing `unit` CI job runs this command after its unit checks; `pnpm check`
therefore retains all migrated checks. The contracts call owned loopback responders, local
subprocesses and temporary filesystems, without live providers or production credentials.

| Selection | Contract |
|---|---|
| Root `pnpm test:contracts` | Release/deploy shell and CLI contracts in `scripts/contracts/*.test.mjs` |
| Backend `pnpm --filter @inside/backend test:contracts` | Worker startup, bank-double ledger/process/HTTP and SMTP in `test/contracts`; the command builds once before Vitest and launches compiled entrypoints |
| Web `pnpm --filter @inside/web test:contracts` | Run-scoped Vite cache lifecycle in the `contracts` project |
| Telegram `pnpm --filter @inside/telegram test:contracts` | Delivery, release workflows, deploy gateway and production smoke shell contracts in `test/contracts` |

These commands use the shared heavy-check slots. Backend unit selection excludes `test/contracts`.
Telegram unit selection includes only `test/unit` and `test/architecture`; Web module selection
includes only `test/module`. Telegram `check:full` also retains its contract selection.
The timer-only process-failure checks and
in-memory bank-double behaviour remain unit tests. Synchronous Telegram commands run through the external owned CLI with a 30-second default deadline;
the deadline sends TERM to its Node owner, which waits for Python's bounded TERM/KILL cleanup before exit.
Other synchronous contract commands have explicit termination budgets; asynchronous process contracts observe close and register cleanup.

## Image builder toolchain

`.github/actions/setup-image-builder` owns the explicit Buildx/BuildKit pair for publication,
Development/Production Compose, native foundation image recovery and manual full-stack smoke.
The daemon image retains an official immutable index digest. `default-load=true` keeps local
image-store results for CLI consumers; the post-bootstrap guard checks the actual client and daemon.
Native recovery runs when this action or its verification script changes. Version sources,
remaining upstream findings and release-source boundaries are recorded in the
[stack audit](../research/2026-11-13-stack-update/image-builder.md).

## Official image inputs

CI service containers, application Dockerfile bases, Compose dependencies and explicit
Testcontainers/SQL inputs select immutable Docker Official Images. The authorized RabbitMQ,
PostgreSQL `18.7-alpine`/`18.7-alpine3.23` and Node `26.13.1-alpine3.24` candidates use public
`ghcr.io/sachkov-inside/` mirrors after the #2117 publication gate. Telegram selects the same
Alpine Node index as Platform. Production-smoke Caddy uses the official `docker.io/library/caddy`
upstream. All retain their official index digests.
References keep the existing version tags and select immutable SHA-256 digests. Release builds
use the same Dockerfiles; the production PostgreSQL foundation and RabbitMQ also use that source.
Consumers do not need registry credentials for these inputs.

### RabbitMQ mirror

The owner authorized mirroring exactly `4.2.4-management-alpine`, `4.2.4-alpine` and
`4.3-management-alpine` in #1337. Their original index digests remain unchanged. The #2117 candidate adds the official
`4.4.0-management-alpine` and `4.4.0-alpine` indexes, pending owner approval before merge. The
[`rabbitmq-mirror.yml`](../../.github/workflows/rabbitmq-mirror.yml) trusted publisher copies the
complete official Docker Hub index with `skopeo copy --all --preserve-digests`, without rebuilding,
adding labels or converting manifest formats. It then requires anonymous GHCR reading, identical
index bytes and identical child manifests, including `linux/amd64` and `linux/arm64`. Its artifacts
retain those manifests. A copy or verification failure fails the publisher; there is no pull retry
or fallback to another registry.

Publishing uses only the job's `GITHUB_TOKEN` with `packages: write`, never a PAT or AWS account.
The publisher checks out no candidate code and accepts no image inputs. It runs on a change to its
workflow on `main`, or on demand on `main`. The owner-authorized bootstrap from
`fix/1337-release-infrastructure` completed in
[run 38125155437](https://github.com/sachkov-inside/platform/actions/runs/38125155437), Source
`bac727908ab087a89e8dbf421830b6b88e19b64a`; its temporary branch trigger has been removed.
Ordinary pull requests and merge groups retain read-only permissions
and do not trigger the publisher. A future new version needs a reviewed publisher/input change.

If the organization creates a package privately, change that package's visibility to public in
GitHub Packages before expecting the anonymous verification or consumers to pass. A successful
authenticated push alone does not satisfy this contract.

### PostgreSQL and Node mirror publication

The owner approved three additional official indexes in [#1396](https://github.com/sachkov-inside/platform/issues/1396),
packet `65c84186ced7744f790fb05000be2ca00f01146c6c2d3a6b9e944d38e013faa2`:
PostgreSQL `18.4-alpine`, PostgreSQL `18.4-alpine3.23` and Node `26.10.0-alpine3.24`.
The initial published digests are recorded in the retained identity receipt below.
The candidate matrix for #2117 now selects Node `26.13.1-alpine3.24` and PostgreSQL
`18.7-alpine`/`18.7-alpine3.23`, pending the owner's publication approval before merge.
This publisher uses the same trusted-main,
job-token-only and complete-index verification contract as the RabbitMQ publisher. It accepts no
branch bootstrap, candidate code, credentials or configurable image input.

The first trusted-main run may create private `postgres` and `node` packages. After verifying that
the exact copies succeeded, change only those two packages to public. Keep the initial failed
anonymous verification as evidence, then rerun its finished publishing jobs after the visibility
change. Copy or identity failures need diagnosis; private visibility is not their assumed cause.
Require successful anonymous index and every child-manifest comparison before any consumer change.
The trusted-main [run38363266243](https://github.com/sachkov-inside/platform/actions/runs/38363266243)
completed all three publishers successfully. The [retained identity receipt](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-1396/official-runtime-mirrors.json)
records equal index bytes and all16/16/4 child manifests, including `linux/amd64` and `linux/arm64`.
Consumers now use those exact public GHCR indexes with unchanged versions and digests. This changes
acquisition inputs; running production processes change only through their separate release procedure.

### Telegram Node acquisition

[#1432](https://github.com/sachkov-inside/platform/issues/1432) retains the Telegram BuildKit
metadata failure from run38400041982, attempt1, source `6df3fe1e`: ECR returned HTTP429
`Data limit exceeded` for Node `26.10.0-bookworm-slim`. The error identifies the acquisition
boundary; the quota consumer and owner remain unknown. A later successful request or build
is not proof that the ECR quota cause was repaired.

Both Telegram Dockerfile stages now read the same official index directly from Docker Hub.
The [identity and failure receipt](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-1432/node-acquisition.json) records the
unchanged index digest, matching current upstream/ECR index bytes, and hash-verified upstream
child manifests. This removes ECR from this Dockerfile's base acquisition. Docker Hub remains
subject to its own availability and anonymous limits; this is no general rate-limit guarantee.
No new public mirror is published, no credentials are added, and no acquisition retry or CI
exception is introduced. The existing Telegram CI job still builds without layer cache and
checks Node version, the unprivileged user and compiled application imports.

### Caddy acquisition

[#1390](https://github.com/sachkov-inside/platform/issues/1390) records two ECR Public failures
for the same Caddy index on run38703582081: `Data limit exceeded`, then `Rate exceeded`.
Both failures occurred before runtime assertions, after the preceding RabbitMQ pull and its existing
one-second interval. The quota consumer and owner remain unknown. Increasing this interval would
not establish or repair the documented anonymous monthly data limit.

The production smoke now selects the official Docker Hub Caddy index directly. The
[identity and failure receipt](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-1390/caddy-acquisition.json) records equal upstream/ECR
index bytes, the unchanged digest and hash-verified `linux/amd64` and `linux/arm64` child manifests.
A local anonymous upstream pull succeeded with existing exact-content layers retained; this is not
a cold hosted-download or runtime proof. Docker Hub remains subject to its own availability and
[anonymous limits](https://docs.docker.com/docker-hub/usage/pulls/). The change removes the failing
ECR acquisition boundary without adding credentials, retries, fallback, preload or mirror publication.

The smoke still prints resolved RabbitMQ/Caddy references and admits each service through a separate
Compose command. Its existing one-second interval remains; it does not reserve a provider quota or
prove the historical origin of throttling. Acquisition failures keep their original error and stop
startup. The process adapter in `scripts/ecr-public-acquisition.test.mjs` preserves the historical
throttle replay, image-input refusal and failed-cleanup checks. Exact-source Production Compose CI
must still verify real acquisition, all runtime assertions and cleanup.

Development CI retains serial acquisition for PostgreSQL, RustFS and Mailpit before its clean-stack
smoke; this explicit group now contains no ECR Public image, so it has no ECR pair to space.
Integration serial enables
`testcontainers:pull` diagnostics so a Docker pull-stream failure is visible before a subsequent
missing-image or cleanup error. These acquisition paths do not retry a failed pull.

Docker publishes this namespace directly ([official announcement](https://www.docker.com/blog/news-from-aws-reinvent-docker-official-images-on-amazon-ecr-public/)).
The [#1306 metadata evidence](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-1306/official-image-manifests.json) records identical
upstream/ECR index digests and verified `linux/amd64` and `linux/arm64` child manifests.
Metadata inspection proves availability and identity, not successful execution. Required CI jobs
still prove service startup, BuildKit builds, Testcontainers and SQL execution.

When changing an image input, verify its tag/digest and required platform manifests against both
official registries. Keep vendor images at their owning source: RustFS, Logto and Mailpit retain
their existing references. Shared CI setup exports `RYUK_CONTAINER_IMAGE` to select the
Testcontainers publisher's `ghcr.io/testcontainers/ryuk:0.14.0` by immutable digest. Its
[publisher workflow](https://github.com/testcontainers/moby-ryuk/blob/0.14.0/.github/workflows/publish-docker-image.yml)
publishes to Hub and GHCR; the metadata evidence above records identical index bytes and required
platform manifests. This input addresses the observed
[Ryuk Hub token timeout](https://github.com/sachkov-inside/platform/actions/runs/37992936027/job/114031539499).
Local commands retain the dependency's Ryuk default unless `RYUK_CONTAINER_IMAGE` is set explicitly.
Other implicit helper inputs remain unchanged. The official-image contract covers the explicit
inputs listed in `scripts/official-image-inputs.test.mjs`, not every internal dependency pull.

## Production smoke worker health observations

The production smoke verifies that all five application workers become unhealthy after the
migration checksum is changed, then become healthy after it is restored. It reads each container's
effective healthcheck through [Docker's JSON template function](https://docs.docker.com/reference/cli/docker/inspect/#get-a-subsection-in-json-format).
Docker's [healthcheck representation](https://github.com/moby/docker-image-spec/blob/main/specs-go/v1/image.go)
uses integer nanoseconds for durations; template display can print `30s` instead.
The smoke validates the active probe, positive interval/timeout/retries and safe probe-window
arithmetic before polling the same container IDs. Its existing observation bound remains the
largest worker probe window plus two polling attempts; the production health policy is unchanged.
It reports success only after it reads the expected state from every worker in the current round.
Failed lookups/inspect, incomplete configuration and invalid states stop the owning smoke with
their primary diagnostics; disposable cleanup retains that failure. These paths do not retry an
inspect failure. Local Bash process adapters cover these observations and errors in
`scripts/production-worker-health.test.mjs`; actual CI smoke still proves the Docker boundary.

SQL setup prints captured stderr for a nonzero Docker exit before the exception traceback.
If cleanup also fails, setup prints that failure and preserves the original exception.
The historical SQL setup exit 125 in
[run 37990329163](https://github.com/sachkov-inside/platform/actions/runs/37990329163/job/114022533381)
ran zero SQL tests and omitted captured stderr. Its precise cause cannot be recovered from that log.
Read the setup stderr on a new failure; another job's pull failure does not establish the SQL cause.

## Merge queue

### Observe one exact CI run

Use the read-only `pnpm ci:wait` command with an actual run ID, or with `--pr` as above:

```bash
pnpm ci:wait --repo sachkov-inside/platform --run-id <run-id> --sha <full-source-sha> --event pull_request --attempt 1 --timeout-seconds 1200
```

For the queue, select its combined SHA and `--event merge_group`. The command reads only the
selected attempt, verifies workflow path, event and SHA, and requires completed jobs plus a real
successful `CI Gate`. It never reruns a workflow. Each API read uses at most 15 seconds of the
single overall budget. Temporary network errors can recover within that budget.
Its JSON outcome distinguishes `success`, `failure`, `missing-run`, `identity-mismatch`,
`incomplete-jobs`, `network-error` and `timeout`; only success returns exit 0. A missing run ends
immediately. A completed run with missing or unfinished jobs also ends immediately. Waiting for
a running run stops at the explicit deadline, retaining a final unresolved network failure when
one prevented observation. Run it through the package command so the repository process owner
closes its own CLI descendants on interruption.

### Enqueue a checked pull request

`main` merges through the GitHub merge queue (owner decision of 2026-09-24). A pull request needs a
successful `CI Gate` on its own head; the ruleset no longer requires the branch to be up to date
with `main`. The queue builds each entry on top of the current `main` plus the entries ahead of it,
runs this workflow for the `merge_group` event and merges only after that combined `CI Gate`
succeeds. Freshness is therefore proved once, by the queue, instead of by rebasing every open branch
after each merge. Add a ready pull request with the queue button or the GraphQL mutation
`enqueuePullRequest(input: {pullRequestId, expectedHeadOid})` through `gh api graphql`; merge
approval under `Owner gates` in `AGENTS.md` is unchanged. `gh pr merge` does not work here: it
queues a pull request only by enabling auto-merge, and auto-merge is off in this repository. Read
`isInMergeQueue` through `gh api graphql`, because `gh pr view --json` has no such field, and read
the outcome from `gh api repos/sachkov-inside/platform/pulls/<number> --jq '.merged, .merge_commit_sha'`.
A direct merge through the REST API answers `405 Changes must be made through the merge queue` even
for a clean pull request. The ruleset changes only by owner decision; an agent never edits it to get
a merge through.

`compose-production` checks the worker drain on whichever `material-assets.cleanup` job the worker
claims while the smoke holds the table lock. That job is not always the smoke's probe: the hourly
schedule can enqueue a cleanup job ahead of it (#728). The smoke log names both job ids and the
number of one-second checks the claim took; measured runs took 1–3 of the 20 allowed.

## Missing CI Gate recovery

On 07.10.2026, runs recorded in [#1085](https://github.com/sachkov-inside/platform/issues/1085)
finished with `failure` despite nine successful jobs and no created `CI Gate`. The same symptom
occurred on pull requests and `merge_group`; full reruns on unchanged SHAs created a successful
gate. Run `37642003271` used the same `ci.yml` Git blob as the inspected baseline, including
`always()` and all nine dependencies. These observations point to GitHub orchestration failure;
they do not establish its internal cause or a global incident.

`.github/workflows/ci-gate-recovery.yml` listens for completed **Application CI** runs through
`workflow_run`. It executes from the default branch with only `actions: write`, without checking
out candidate code, downloading artifacts or publishing checks. Recovery sends one full-rerun
request only when all of these conditions hold:

- The original workflow path is `.github/workflows/ci.yml`, the event is `pull_request` or
  `merge_group`, and the latest attempt is the first attempt, completed with `failure`.
- Its attempt-specific list contains exactly the known plan/check jobs and no `CI Gate`. The
  planner succeeded; every sibling completed successfully or was skipped. Failed, cancelled,
  unfinished or missing jobs prevent recovery. Skips may be exclusions: the real rerun gate
  validates them against the recomputed plan; recovery itself never declares success.
- The planner is named **Coverage plan (isolated reruns)**. This marks the workflow revision
  with separate rerun concurrency. Legacy workflows retain their original configuration on rerun
  and require manual recovery.
- No newer run was returned for the same workflow, event and branch, and a final read confirms
  that the original is still on its failed first attempt. The concurrency separation protects the
  newer first attempt even if it appears after these reads.

Release workflow calls are outside recovery. Subsequent attempts are not automatically recovered.
The rerun uses the original source revision and must produce the real required `CI Gate`; branch
protection is unchanged. An isolated rerun can continue checking an older SHA after a new commit,
so recovery can spend one additional full CI run without checking the latest candidate.

Read requests allow three retries for transient API errors. The rerun POST has no request retries:
an HTTP error can be ambiguous, and #1085 also records duplicate attempts after an accepted write.
A rejected request leaves the recovery workflow red. Inspect the original run's latest attempt
and active CI for that pull request before manually rerunning the recovery workflow. If the
original already advanced, do not request another full rerun. For a legacy workflow, inspect
active CI before using `gh run rerun <original-run-id>`; its old concurrency can cancel another run.
Persistent GitHub failure still requires operator intervention: GitHub must deliver the event and
accept the rerun request. Live automatic recovery of a provider incident was not exercised by
#1085's pull request; its tests execute the actual inline script with a substituted API.

`scripts/ci-gate-recovery.test.mjs` runs through `pnpm test:tooling` and `pnpm check`. It checks the
eligible symptom, ineligible job results, created gates, legacy names, later attempts, newer runs,
an original run changed before the write, and visible POST failure. The existing CI workflow
contract protects the separate rerun concurrency expression.

## Integration suites

The bounded payment/access corpus (#2245) uses seeds `1`, `7`, `42`, `2245` and real
backend modules with migrated PostgreSQL. Replay one seed with
`PROPERTY_SEED=42 pnpm --filter @inside/backend test:integration billing-sequences.test.ts lifetime-product-content-access.test.ts`.
Payment failures report the original trace and a greedy reduced trace (at most 32 fresh-scenario
replays). The bounds are sampling evidence, not an exhaustive proof; the reducer's negative
fixture is `test/unit/bounded-sequences.test.ts`. Bank failures stay inside the owned bank double.

`pnpm pilot:payment-mutations` is an opt-in five-variant experiment on the payment capture
predicate (#2251), never a repository-wide CI gate. It tests an archived HEAD in a disposable
copy with offline dependencies and real isolated PostgreSQL; commit the source to test first.
The successful seven-case baseline, expected assertion failures, equivalent survivor and uncovered
refund survivor are described in [the pilot report](../research/2026-11-16-payment-mutation-pilot.md).
Logs and JSON remain under `.reports/2251/mutations` by default; an optional first argument changes
the report directory. A missing cached dependency or changed predicate stops the pilot.



Integration tests are split into two Vitest projects in `apps/backend/vitest.integration.config.mts`.
`integration` runs files in parallel against one PostgreSQL container shared by both projects; `createMigratedTestDatabase`
copies a template migrated once per run, while migration tests start from an empty database with
`createTestDatabase`. `integration-serial` holds the files that also own a RabbitMQ broker, kill
worker processes or write the machine-wide worker readiness file; they run one at a time, so they
measure behaviour rather than runner load. `scripts/integration-serial-files.test.mjs` fails when a
file that starts a RabbitMQ broker, forks a crash process or runs a worker is missing from that list.
The pinned Testcontainers 12.2.1 patch (#1315) rejects Docker pull-stream `error`/`errorDetail`
messages and transport errors, closes a failed pull stream, and inspects the requested image before
acquisition returns. A completed stream alone does not prove local image availability. The contract
`apps/backend/test/contracts/postgres-acquisition.test.ts` exercises the real PostgreSQL global setup
against an owned loopback Docker API, including cached-image disappearance and failed-stream cleanup.
This preserves primary pull diagnostics; it does not identify or repair the registry/provider cause
of the historical PostgreSQL failure in #1315. Version and digest remain pinned.

PostgreSQL global setup starts its container only for the root project; child projects inherit
the setup but receive the root's provided database context without starting another container.
The full command and either `--project` selection
therefore start one PostgreSQL container, plus at most one RustFS or RabbitMQ container at a time,
and the Testcontainers Ryuk cleanup container. This bound describes one invocation; other sessions
own their own containers.

The root config caps file workers using `test/integration/setup/worker-budget.ts`: one worker per
two available CPU slots and per 2 GiB of available host memory, rounded down, with a minimum of one.
The smaller limit wins. Local runs additionally cap this budget at two file workers (#1151);
GitHub-hosted runners reserve one CPU slot and 2 GiB of available memory, allow 1 GiB per active
file, and cap the result at three workers, with a minimum of one (#1510). This policy requires both
`GITHUB_ACTIONS=true` and `RUNNER_ENVIRONMENT=github-hosted`; self-hosted runners retain the shared
resource budget. CI logs its CPU, available-memory snapshot and chosen worker limit.
Each integration project names its worker limit; the serial
project sets one. The memory input is Node's `process.availableMemory()`: it accounts for Linux
cgroup memory limits; on macOS, it includes free, inactive and purgeable pages without applying a
process memory limit. The shared-runner budget allows
1 GiB per active file and retains half the available memory and CPU slots for the runner, Docker
and another session. The #569 local baseline samples on 06.10.2026 reached 402 MiB per fork; 1 GiB also
allows room for PostgreSQL work. The topology bounds the number of containers; PostgreSQL CPU and
memory usage still depend on the number of active files.
This is a startup snapshot, not a reservation against later external load.
A shared machine with four available CPU slots and at least 4 GiB of available memory runs two files at once.
A dedicated GitHub-hosted runner with four CPU slots and at least 5 GiB available runs three.
Full-stack Playwright disables Git diff capture to avoid fetching a missing PR base; commit metadata
and source-bound CI evidence remain available. Failure screenshots and traces remain enabled.
Explicit Vitest `--maxWorkers` overrides the automatic budget; `--no-file-parallelism` runs one file
at a time for comparison. The separate serial project retains its one-file limit.

The default test and hook budgets in the same config only stop a stuck run: a test that needs more
names its own budget; [flaky tests](../agents/testing.md#flaky-tests) covers a test that passes only
with more time.

## Access checks

The access-check matrix `apps/backend/test/access-scenarios/access-check-matrix.ts` names, for each
Account state, action, surface and level, the test that proves it (#902). This table says where each
level runs:

| When | Checks | Job or command |
|---|---|---|
| Affected PR and Platform queue | Matrix completeness: every cited file exists and declares `test(` or `it(` with the cited name; every production cell that cites the production pass has a pass cell `<row>@<transport>` in `apps/web/test/production/pass-config.ts` (`apps/backend/test/unit/access-check-matrix.test.ts`) | `unit` |
| Affected PR and Platform queue | Production pass logic without network: request allowlist, cell verdict with deferred cells, report and secret redaction (`apps/web/test/module/production-access-*.test.ts`) | `unit` |
| Affected PR and Platform queue | Facade on PostgreSQL in `apps/backend/test/integration`: `access-scenarios`, `payment-access-matrix`, `product-access`, `product-tasks`, `billing-operations`, `reading-activity`, `bookmarks`; real Nest HTTP: `scoped-access-http`, `billing-pricing-http`, `accounts-api`, `reading-activity-http`; real learner MCP transport: `scoped-learner-access-mcp` | `integration` |
| Affected PR and Platform queue | Web/BFF owner billing scenario `apps/web/test/fullstack/enrollment.spec.ts` through `pnpm smoke:enrollments` | `integration` |
| Platform merge queue and missing release coverage | The other Web/BFF access scenarios the matrix cites: `material-reader`, `material-authoring`, `learning-practice` and `access-identities` in `apps/web/test/fullstack` | `fullstack` |
| Before a release | Exact-source coverage receipts; reuse trusted successful CI or manual evidence | [verification evidence policy](../agents/release-evidence.md) |

| After a deploy or rollback | Production pass with test identities against production: the job `Production access pass` in `deploy.yml`, also run by hand through `workflow_dispatch` | [production release](production-release.md#проход-доступа-после-выпуска) |

A matrix cell at the `production` level is proved only by the production pass. The pass is a check
after a deploy, not a merge condition.

## Suites outside CI

These Playwright suites are deliberate manual proofs and do not run in CI:

| Suite | Why it is manual | How to run |
|---|---|---|
| `playwright.editor.config.ts` | needs the real editor, API and isolated PostgreSQL from `pnpm editor:local` | [local editor acceptance](local-acceptance-editor.md) |
| `playwright.identity.config.ts` | needs the Logto identity stand; `pnpm identity:proof:hardening` runs `identity-proof.spec.ts`, and `telegram-sign-in.spec.ts` needs its own stand with the `inside-telegram` provider | [Compose stack contents](local-compose-stack.md), [Telegram sign-in](../verification/telegram-sign-in-local.md) |

`scripts/playwright-specs-load.test.mjs` still loads every suite in `unit`, so a broken spec file
fails CI even when the suite itself is manual. Listing runs without `WEB_BASE_URL`,
`BACKEND_BASE_URL`, `LOGTO_ENDPOINT` and `IDENTITY_PROOF_MAILPIT_PORT`; missing settings never exempt
a configuration. The identity specs require their settings in `beforeAll`, at execution, and the
same tooling test checks that an absent or empty required setting fails with its name.

The host-process `pnpm smoke:fullstack` is intentionally not a per-pull-request job and not part of
`CI Gate` on ordinary Web/Backend PRs; it runs in full Platform queue coverage and release gaps. For release coverage or local diagnosis, use the
[verification evidence policy](../agents/release-evidence.md).

## Manual full-stack smoke

### Reader startup JavaScript budget

`keeps reader startup JavaScript within its CPU budget` in
`apps/web/test/fullstack/material-reader.spec.ts` checks the initial JavaScript execution of the
representative public Material, including its hydration and public shell. Both full-stack projects
run it: desktop Chromium at 1440 × 1024 and mobile Chromium at 390 × 844. Each test starts with a
fresh browser context on the production build, at native CPU speed without emulated throttling.

The budget is 200 ms of renderer-thread CPU time. CDP `Performance.enable` selects `threadTicks`;
the test subtracts the `ScriptDuration` counter before navigation from the next snapshot taken
after observing the reading action become `anonymous`. That browser-rendered state proves the
action is hydrated. The test separately checks that the captured `/auth/status` response is HTTP
200 with `state: "guest"` and `accountId: null`; an authentication failure cannot pass as readiness.
The test sends no input before measuring. Waiting for
HTTP responses and time when the renderer thread is not scheduled do not consume this budget.
The measured value and profile are logged and attached as `reader-startup-cpu` JSON in the
Playwright report, so successful full-stack runs keep the measurement in their job log too.
A missing counter, unsupported thread clock or zero execution fails the test.

This is an initial JavaScript work budget, not an elapsed hydration deadline or an INP guarantee
for a particular device. It measures the `ScriptDuration` counter up to the second snapshot,
including any recorded script work between readiness and that snapshot.
`ScriptDuration` excludes nested layout and style recalculation; it can include compilation nested
in script execution. Separate compilation, layout and paint budgets are outside this check.
The existing representative-Material test still checks INP after readiness (#933). The startup
budget runs with the full-stack smoke, queue, release gaps and locally; it runs in required CI when the selected plan includes `fullstack`.

`.github/workflows/nightly-fullstack.yml` runs `pnpm smoke:fullstack` only on demand through `workflow_dispatch`; #1430 removed its schedule. It is not a required check and never blocks a
merge. The job mirrors the documented host fallback on a clean `ubuntu-24.04` runner: frozen
install, Chromium, `cp .env.example .env`, `pnpm infra:up` for Compose PostgreSQL and Object
Storage, then the smoke with its own `inside_checks` database. The smoke job is read-only and reads
no repository or environment secrets. A separate failure-report job has `issues: write`; it uses
only `github.token`. A new run waits for the previous one on the same ref instead of overlapping it.

The smoke includes `apps/web/test/fullstack/access-identities.spec.ts` (#904). It signs in separate
identities through the real Web/BFF: a Materials-only Account, a Billing-only Account, a learner
whose only access is a tier scoped to one Product, and two ordinary Accounts. The `fullstack` CI job covers these browser paths for queue and conservative PR plans. A release
needs trusted matching coverage or execution of this gap on the captured release commit ([release](release.md#1-что-выпускаем)).

Where to look:

- Results: the Actions tab, workflow **Nightly full-stack smoke**, or
  `gh run list --workflow nightly-fullstack.yml`.
- A failed smoke job on `main` creates an Issue titled **Nightly full-stack smoke: падение на main**,
  labelled `needs-triage` and assigned to `KirillSachkov`. Further failures update its body with
  the latest run and source SHA. After fixing the cause, confirm a green run on `main` and close
  the Issue. Failed branch experiments do not create tracker notifications. A failed report job
  leaves the workflow red; it does not hide a denied GitHub write.
- On failure the run keeps Playwright traces and screenshots (`apps/web/test-results`,
  `apps/web/playwright-report`), the smoke's evidence snapshots, Compose service state and the
  latest 500 infrastructure log lines for seven days. `runner-load.txt` samples memory, runnable
  processes and CPU usage through `vmstat` every five seconds during the smoke. The job log
  contains the retained output of the API, MCP and web processes.
- Run it by hand for a branch: `gh workflow run nightly-fullstack.yml --ref <branch>`.

A red full-stack run requires diagnosis. An MCP validation error names the rejected tool and nested
field; check the probe against that tool's contract. An unavailable page alone does not prove a
contract mismatch: inspect the Playwright trace, API/Web output and load samples. Locate the
source of a `TimeoutError` in its stack: server-side fetch and Playwright actions have different
budgets. Load samples help investigate its cause, but do not prove it.
Budgets and retries follow [flaky tests](../agents/testing.md#flaky-tests). For a branch failure,
open or reopen a Platform issue when diagnosis finds a defect.

The [#589 evidence](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-589/README.md) records measured CI cost, the mechanism choice
and the inventory of probes outside the pull-request gate.

## Manual flake investigation

`.github/workflows/nightly-flake-hunt.yml` supports only `workflow_dispatch`; #1430 removed its daily schedule. It is outside `CI Gate`. Each suite runs five times independently, including
after a failed sample; Playwright and Vitest retries are explicitly zero. A failed sample keeps
the matrix job red even when the next four pass. This is detection, not recovery of a failed gate.

The matrix covers Web E2E and navigation on one production build, Storybook, browser-engines,
both backend integration projects, and the unit and local contract commands from `check:unit`: backend, Web module,
Telegram, legal, access-capabilities, Node tooling, authoring, practice-review, backend/Web contracts and release/deploy shell contracts. It does not repeat
build/static checks, live production probes, or the separate manual full-stack smoke.

Each matrix job uploads `flake-<suite>-<run_attempt>` for seven days, including successful samples.
Each command and iteration has its own JSON reporter output, normalized observations, exit status
and log. Web E2E/navigation retain failed traces, screenshots and the existing per-test videos.
Storybook retains failed browser traces and screenshots; browser-engines copies its existing
diagnostics before the next invocation can replace them. A setup error or absent/malformed report
keeps the job red; missing samples never count as passes. The job summary shows observed failures
over executed samples and skipped samples for each test identity (suite, file, command/project and
full name). Playwright includes its real project name. Vitest's JSON reporter omits project names,
so its identity uses the command selecting the tests. Integration and integration-serial run
separately through their owning package scripts and remain separate in the table and Issues.
When parameterized cases have identical full names, the report keeps the full name and adds a
case index within that file/name group. Vitest JSON retains declaration order; Node observations
are sorted by testId. Unrelated tests do not affect this index. Reordering identically named cases
or removing duplicate names can change their identity; give cases distinct names to avoid that limit.
The unit-job inventory comes from the workspace package manifests, root Node test scripts and
the `check:contracts` aggregate,
the same sources `check:unit` uses; unsupported new command syntax fails visibly.

Only the reporting job has `issues: write`. It runs exclusively for manual runs on `main`,
checks out that run's trusted main SHA and downloads data artifacts from the same run. Branch
experiments execute with read-only permissions and do not create Issues. A test that fails at least
once creates a `needs-triage` Issue with its failure fraction, SHA, attempt and artifact link.
Further failures update the open Issue identified by its stable body marker, even if its label or
title changed. A denied GitHub write fails the reporting job. After fixing the cause, confirm a
green run on `main` and close the Issue; a 100% failure fraction may indicate a permanent defect.

Cost and duration are bounded by the matrix timeouts, not measured production baselines yet:

| Suite | Runner-minute ceiling per manual run, including setup |
|---|---:|
| Web E2E and navigation | 90 |
| Storybook | 60 |
| Browser-engines | 60 |
| Integration | 120 |
| Unit | 90 |
| Reporting | 5 |
| Total | 425 |

At most two test jobs run together. The sum above is also a conservative wall-time ceiling after
runner allocation, excluding GitHub queue time. Manual runs and reruns consume the repository's GitHub Actions allowance and artifact storage.
These timeout ceilings are not measured average consumption; no recurring monthly usage is scheduled.

For a quick reporting exercise, dispatch with `fixture=true`. Only the deliberately alternating
fixture runs, with three failures out of five and no retries. Its test job is intentionally red.
On `main`, the report creates one fixture Issue; a second dispatch updates it. Close the exercise
Issue after confirming the artifact links and both run URLs. The fixture mode has a 15 runner-minute
ceiling (10 for samples, five for reporting), and never modifies a production test.

```bash
gh workflow run nightly-flake-hunt.yml --ref main -f fixture=true
gh run list --workflow nightly-flake-hunt.yml
```

The local executable fixture/CLI tests use a substituted GitHub client to prove creation, updates
and denied-write handling without tracker pollution. The full five-suite workflow must be verified
by an Actions run; these local tests do not claim that all browser/container suites passed.

## Diagnostics and cleanup

Pull-request CI uploads the Playwright HTML report and `test-results` of each `Web browser (…)`
and `Full-stack browser (…)` job after a failure and after a passed run, so the owner can take
evidence from a passed run (#2187). The merge queue and release calls through `workflow_call`
upload them only after a failure. In `Web browser (…)` the navigation suite writes its own report
to `playwright-report/navigation` inside the same artifact. Passed runs carry no traces or
screenshots: Playwright keeps them only for failed tests. Other jobs and the manual full-stack
smoke upload diagnostics only after a failure; the exceptions are the cache preparation
observations of `Production checks (cache)`, uploaded after a passed or failed proof, and the
source evidence of every passing `CI Gate`. The flake hunt retains every sample as described above. Compose jobs capture service state
and at most the latest 500 log lines before cleanup. CI artifacts are retained for seven days.

The full-stack smoke writes one `fullstack-first-failure` JSON record to the CI log when
its Playwright reporter signals the first test failure, before cleanup. `capturedAt` records
that signal's UTC observation time. `sourceSha`, `runId` and `runAttempt` accept only validated
`GITHUB_SHA`, `GITHUB_RUN_ID` and `GITHUB_RUN_ATTEMPT` values; missing or invalid values become
`null`. Process entries retain redacted output, status, `spawnedAt` and `exitedAt`.
These timestamps observe the owned supervisor, whose exit follows command-tree cleanup;
they do not establish application readiness or the exact worker exit time. An exit not yet
observed at capture stays `null`. Match the record with the request trace and Web/API output;
temporal proximity alone does not prove the cause of a transport failure.

The Telegram reminder test in `apps/web/test/e2e/account-cabinet.spec.ts` (#999) and
`unlinked Account sees centered onboarding once per authenticated session` in
`apps/web/test/e2e/routes.spec.ts` (#1080) also retain a video on failure. Web E2E uploads
`playwright-report` (including the error's call log) and
`test-results` (including `trace.zip` and the video) as `web-e2e-playwright-<profile>-<run_attempt>`.
Each CI attempt has its own artifact name, so a rerun does not replace the earlier failure.
For a stuck reopen, inspect the reminder click after closing the dialog in the trace, its call
log, and the video. Download the artifact before its seven-day retention expires.
For a stuck onboarding reload, inspect the failing `page.reload` call and its pending navigation
event in the trace. Check the document and unfinished resource requests, the `/auth/status` and
`/api/account` responses, and the video around the reload. Copy local `test-results` and
`playwright-report` before another Playwright invocation replaces them. Attach the run URL,
attempt number, head SHA and downloaded artifact to #1080; it remains open until a captured
natural failure establishes the cause.

The narrow WebKit Telegram geometry test also saves `failure.json` with its pending step, last
completed step, viewport width and completed step durations (#1110). It exports a Playwright trace
for each viewport reached before the failure, including test timeouts. The phase file also records
the pending step's start and failure observation on one monotonic clock, plus initial/failure
runner CPU counters, load and memory, worker CPU/memory usage, and
best-effort Linux `/proc` and cgroup readings. Missing Linux readings carry their errors rather
than suppressing the other diagnostics. `webkit-log.json` retains `pw:browser` (including browser
stderr) and `pw:protocol` output only from the geometry scenario. Collection stops when the test
finishes, before asynchronous failure cleanup. The collector uses Playwright
1.63.0's exported `utilsBundle.debug` instance; its runtime shape and real browser output are
checked by `webkit-failure-diagnostics.test.ts`. The log keeps up to 2 MiB of initial messages and
2 MiB of final messages; it reports omitted entries. A failure before the first trace starts
still retains the phase file and browser log. The UI job uploads these files as
`browser-engines-playwright-<run_attempt>`; a successful test removes its diagnostic directory.
The test keeps its 30-second budget and does not retry. Inspect the pending step before choosing
a fix; #1110 remains open until a captured failure establishes the cause.

The full-stack scenario `Billing-only opens billing tools and is denied a Materials mutation
without a durable effect` (#1136) retains video of the Billing-only context, including the
first-sign-in helper's page that closes before the scenario continues. The helper observes the
open dialog's terms-unavailable alert as a terminal failure and reports it directly, rather than
waiting for an acceptance button or redirect that this state cannot produce. This does not retry
the request or prove the cause of backend unavailability; all 15-second wait budgets remain.
The full-stack configuration
also writes an HTML report with the error's call log. The manual full-stack job uploads it and `test-results`
as `nightly-fullstack-diagnostics-<run_attempt>` for seven days. Copy local `test-results` and
`playwright-report` before another invocation replaces them. At a first-sign-in timeout, inspect
the WelcomeDialog contents in the trace and video: the original #1135 trace showed the terms
unavailable alert, with no acceptance button. Compare the welcome request time with API/MCP
restart and readiness logs; that original run also recorded a generated Prisma client change and
process restart. This timing does not establish the cause of the unavailable terms response.
Attach the run URL, attempt, head SHA and artifacts to #1136; keep it open until a captured failure
establishes the cause.

The image-variants full-stack test attaches `image-first-failure` JSON before browser teardown
when its first attempt fails. It retains up to 64 image requests with local request IDs, redirect
links, response/failure state and Playwright timings, plus up to 32 image elements with
`currentSrc`, `complete` and `naturalWidth`. URLs omit credentials, query and fragment; non-HTTP
sources and browser error text are omitted. Each URL is limited to 512 characters. Browser
state collection has a one-second diagnostic budget and cannot change the original test result.
This evidence distinguishes a pending redirected request from a failed response; it does not
establish the historical transport cause in #1865. The existing assertions, timeouts and retries
remain the authority for success.

Before Compose cleanup, `compose-failure-diagnostics.sh` captures MinIO (`object-storage`)
even when healthy. Its JSON contains only running/health/restart state and CPU, memory,
network, block-I/O and process counts. Each Docker observation has a two-second and 4-KiB
output budget; unavailable observations become `null`. The collector runs directly from a fresh
checkout before dependency installation. If the collector cannot run, the shell retains only
allowlisted lifecycle status and health, with `collector: "unavailable"` and null resources.
MinIO environment, health command output
and raw server logs are never retained by this capture. Other failed containers keep the existing
diagnostic path. Capture and cleanup do not authorize a retry.

Every Compose job owns an isolated project on its runner and removes containers, networks and
volumes even after a failed command. The production smoke additionally removes locally built
images. It embeds a synthetic release identity, supplies the exact local image IDs to production
Compose, and proves fresh/upgrade/N-1 migrations, `pg-boss` resume, release/schema readiness,
worker drain/no-overlap, TLS and positive/negative routes without application or provider writes.
Pull-request CI does not publish packages, use GHCR permissions, deploy to a server or read
production configuration. `.github/workflows/release.yml` calls CI with read-only contents and Actions access,
for missing coverage, then publishes packages in a separately permissioned matrix job. The reusable release call skips
the release-image smoke already proved by pull-request CI, so its publish job builds each candidate
image only once. Release finalization receives only non-secret image identity artifacts from the
current run.

The executable workflow contract lives in `scripts/ci-workflow-contract.test.mjs` and runs through
`pnpm test:tooling` and therefore `pnpm check`. It protects triggers (including `merge_group`),
permissions, action pinning in the workflow and the setup action, the available `check:*` command mapping, selected-plan job dependencies and artifact retention from configuration drift, for both the pull-request
workflow and the manual full-stack workflow.

The release, deployment and manifest policies have executable contracts in
`scripts/release-workflow-contract.test.mjs`, `scripts/contracts/deployment-workflow-contract.test.mjs`,
`scripts/contracts/release-image-contract.test.mjs`, `scripts/contracts/release-contract.test.mjs`,
`scripts/contracts/release-rollback-proof.test.mjs` and the production deployment tests. Fixtures cover
next/duplicate/stale ordinals,
bare/mutable/discontinuous retained history and mismatched image results. The workflow contract
checks the least-privilege boundary against both the release workflow and one over-privileged
negative fixture.

Independent Telegram publication and deployment use root `telegram-release.yml` and
`telegram-deploy.yml`. Their owning [production runbook](../../apps/telegram/docs/operations/production.md)
defines the two trusted source families, environment and rollback contract.

## CI history report

`CI stability history` reads the previous seven days of Application CI once a week, or on manual
request. It runs the collector, not the test suites. The full flake hunt remains manual, with five
independent samples and retries disabled. The history job uses the existing read-only GitHub token
(`contents: read`, `actions: read`), produces JSON and a summary retained for seven days, and sends
no notifications or GitHub mutations. It does not decide whether required CI can pass.

For local investigation, run `node scripts/ci-stability-report.mjs owner/repository output-directory`;
`--until=ISO-UTC` fixes the end of the seven-day period. The report records collector source, period,
run source, PR references supplied by GitHub, every fetched attempt, stage duration and outcome.
Limits are explicit in JSON: 100 runs, three attempts per run, 500 jobs, two pages per collection
(`--max-pages=1..5`), 300 GET requests, 1 MiB stdout allowance per failed-job log, a 20 MiB shared log admission budget
and 120 seconds of collection. Each log read reserves its allowance before starting. Success charges
actual stdout bytes; failure charges the full reservation or observed partial stdout when larger.
JSON separates captured stdout (`logBytes`) from charged budget (`logBudgetBytesCharged`). Node's
`maxBuffer` may capture an extra chunk, so the final capture/charge can exceed the admission budget;
no further log read is admitted afterward. Hidden `gh` buffering and network traffic are outside
this budget, which is not a wire-transfer limit. API failures, malformed responses, expired/missing logs, pagination or budget limits
mark coverage incomplete. A collector success means the report was written; it never overrides CI.

The existing nightly identity helper owns suite/file/project/test hashing. Recognized Vitest
`FAIL file > test` and Playwright numbered failure lines retain file and test identity; GitHub
log timestamps and workspace command prefixes are stripped. Matrix job names for Unit checks,
Web browser, Full-stack browser, Integration checks and Production checks use their suite family for hashing, so shard
placement changes do not split a test signature. Original job names remain in failure/job provenance,
and Playwright project remains part of test identity. Raw logs and assertion payloads are
not saved in this report. Unrecognized output remains an unknown job failure, rather than one
shared test signature. Cancelled jobs and confirmed runner/setup failures stay separate. A test
signature identifies an observation, not a proven root cause or an automatic flaky label. A
regression needs diagnosis even if another attempt passes. First failure and later job attempts
from every run observing the signature remain visible, deduplicated by run/attempt/job. A recheck
compares the same original job name within its run; the summary names its run, attempt and source; a successful job without matching per-test evidence is explicitly
`job-success-test-unconfirmed`. Cross-PR recurrence raises diagnosis priority under [ship](../agents/ship.md#ci-failures).

Telegram gateway contracts write safe first-failure artifacts to
`ci-artifacts/telegram-deploy-gateway`. Both Telegram full checks and the unit contract matrix
upload that directory on failure with run/attempt-specific names and seven-day retention. Existing
full-stack browser and infrastructure uploads remain the diagnostic authority for their failures.

### Stack update mirror packet (#2117)

The exact five new inputs belong to
[`mirror-packet.json`](../research/2026-11-13-stack-update/mirror-packet.json).
This candidate packet is not publication permission. The supporting PR keeps every application
consumer on the previously published inputs. Its merge needs explicit owner approval for the
resulting automatic publication on trusted `main`; there is no branch bootstrap, PAT or dynamic input.
After successful anonymous equality checks of each index and every child manifest, including
amd64/arm64, the application update may select those copies and run its full CI. That update,
application release and production deployment retain their own owner gates.

## Executable payment/access model

`pnpm pilot:payment-model` explores the finite one-Purchase reference model (#2252) and writes
`.reports/2252/model.json`. It exits nonzero on a counterexample or a truncated search. The default
bounds are depth12 and2000states; normal exploration closes before them. The cheap checker and
negative models run in `scripts/payment-access-model.test.mjs` with normal tooling tests.
[The model report](../research/2026-11-16-payment-access-model.md) records assumptions, replay traces,
real-test mapping and the separate audit9 evaluation. The model does not replace PostgreSQL,
transport, clock/version adapter or multi-Purchase acceptance tests.
