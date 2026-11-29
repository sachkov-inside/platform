# Disposable Logto identity proof

This environment proves the application flow for #49 and the pinned-runtime hardening gates for
#116. It is intentionally separate from the Platform Compose project and is not a production
deployment template.

Start the complete local proof from the repository root:

```bash
pnpm identity:proof:start
```

The command builds and starts the pinned Experience UI fork, Logto, its own PostgreSQL, Mailpit and
the Platform PostgreSQL. An idempotent bootstrap reads the pinned seed's disposable Management API
credential from the isolated Logto database, then configures the SMTP connector, API resource,
confidential web application, sign-in experience, branding and custom JWT through the Logto
Management API. It runs Platform migrations, writes generated local application credentials only
to ignored `.identity-proof/platform.env`, and starts the web/backend development processes. It
refuses to reuse a Compose environment owned by another session. No Console setup,
real email, deployment or production credential is involved.

The launcher loads the generated environment before Platform migrations and application startup.
It does not require a root `.env`. To move the application listeners and the registered Logto
resource/callback URLs together, set the supported port overrides on the start command:

```bash
IDENTITY_PROOF_WEB_PORT=3500 IDENTITY_PROOF_API_PORT=3501 pnpm identity:proof:start
```

The bootstrap registers `/callback` as the only application redirect URI. Authentication session
state remains owned by the official Logto BFF integration.

After startup, use any disposable email address in the application. Read its verification code in
Mailpit. Without overrides, the public endpoints are:

- Logto: `https://identity.inside.localhost:3301`
- Logto Console: `https://identity.inside.localhost:3302`
- Mailpit: `http://127.0.0.1:8026`
- Platform: `http://127.0.0.1:3000`

The same bootstrap also configures the sign-in of the local stand, where Logto runs inside the
Platform Compose project behind the `identity` profile. `pnpm local:stand` sets `LOGTO_ON_STAND=true`,
which points the bootstrap at that project and makes it write the stand's generated values to
`.identity-proof/stand.env`. Both stands build the same pinned image; this environment stays
separate because it owns and destroys its own volumes, which a stand holding the owner's data must
never do. See [one stand](../../../docs/runbooks/local-stand.md#one-stand-sign-in-and-purchase).

Stop the complete `identity:proof:start` session with `Ctrl+C`; its ownership-aware launcher stops
both Compose projects without deleting either database. If only `identity:proof:up` was run, stop
that isolated proof environment explicitly:

```bash
pnpm identity:proof:down
```

## Production sign-in methods

Telegram is the primary entry and the only self-service registration method. The waiting page
offers «Войти по почте» when Logto has email verification-code sign-in enabled. The link keeps
the current OIDC interaction, including the destination chosen on Platform. A confirmed sign-in
email works for both newly linked and existing Accounts. The production access pass can still
sign its pre-provisioned email identities in with an operator-issued one-time token.

Provisioning lives in the production Logto database. To enable the method for #2520:

1. Deploy fork `inside.17` using the [production Logto runbook](../../../docs/runbooks/production-foundation.md#обновление-logto).
   This fork enforces the registration rule on the Experience API when the sign-up identifier
   list is empty. It accepts the verified Telegram connector and the operator-issued one-time
   token. Keep the existing Telegram connector, terms settings and JWT customizer.
2. Check the Account Center email permission is `Edit` and that sign-in
   (`SignIn`) and attachment (`BindNewIdentifier`) email templates are configured in SMTP.
   Apply this partial update to `PATCH /api/sign-in-exp` via Logto Management API:

   ```json
   {
     "signIn": {
       "methods": [
         { "identifier": "email", "password": false, "verificationCode": true, "isPasswordPrimary": false }
       ]
     },
     "signUp": { "identifiers": [], "password": false, "verify": true },
     "signInMode": "SignInAndRegister"
   }
   ```

3. Deploy Web with the restored panel. With a synthetic Account, verify Telegram registration,
   first email attachment, return to the same Account by email code, and the existing access pass.
   An unknown email cannot complete registration. After verifying an unknown address, the
   Russian alert directs the user to sign in through Telegram and add the address in their
   personal account. Apply the `description.sign_in_id_does_not_exist_alert` phrase from
   `scripts/identity-proof-bootstrap.mjs` to the production Russian custom phrases, preserving
   the existing translations.

To revert, restore the previous Web release and set `signIn.methods` back to `[]`. Keep
`signUp.identifiers` empty and keep `signInMode` as `SignInAndRegister`. Confirm Telegram and the
one-time access pass before restoring an older Logto image. Confirmed addresses remain stored
when the email entry is disabled.

The local bootstrap enables email sign-in and uses the same registration settings whenever
`TELEGRAM_SIGN_IN_ENABLED=true`. Email-only disposable proofs retain email registration so they
can create their own test Accounts.

## Frozen artifacts

[`versions.json`](./versions.json) is the machine-readable ledger. The custom Logto image starts
from the official `1.46.0` multi-platform image by exact digest. That image corresponds to upstream
revision `d179bf9d2d51104236a342b90c2841df66e4ba5b`. PostgreSQL, Mailpit, `@logto/next`, `@logto/node` and `jose` are
also exact-versioned; the tooling test rejects floating image references.

Logto 1.42 and later refuse to start on a database without the alterations of their version. Every
Compose start therefore runs `node packages/cli/bin/logto.js db alt deploy <version>` after the seed: on an empty
database the seed is already current, on an existing one the alterations bring it to the pinned
version. The tooling test keeps the target equal to `versions.json`.

Fork revision `inside.2` replaces exactly four upstream Experience files and applies the reviewed
[`patches/issue-116-logto-proof.patch`](./patches/issue-116-logto-proof.patch):

- `Layout/AppLayout/index.tsx` removes the provider signature from every state;
- `Layout/AppLayout/index.module.scss` removes the now-unused signature placement and applies the
  Platform light surfaces;
- `containers/VerificationCode/use-sign-in-flow-code-verification.ts` turns a verified unknown
  email into a registration without the redundant provider confirmation;
- `utils/sign-in-experience.ts` replaces the provider fallback title with the public website name (`sachkov.dev`).

The issue #116 patch keeps recipient throttling inside Logto. It makes the existing 10-send,
600-second normalized-recipient guard atomic, retains reservations across ambiguous SMTP failures,
redacts sensitive audit/webhook fields, removes raw SMTP provider errors and provides generic
Russian rate-limit copy. Platform does not add a mail relay, quota table, attempt cookie, CAPTCHA,
reauthentication protocol or second authentication session.

Fork revision `inside.15` names the project sachkov.dev on the Telegram sign-in page and in the
fallback sign-in title (#2072, PR #2097). Sign-in behaviour is unchanged.

Fork revision `inside.14` makes Telegram sign-in independent of the device wall clock.
The identity status route returns the remaining lifetime in `expiresInMilliseconds`, calculated
on the server. The waiting page uses that duration and a monotonic five-minute polling budget;
`expiresAt` remains available for compatibility. Server expiration and callback validation remain
authoritative. Browser regressions cover clock skew, a wall-clock adjustment during waiting and
expiration while the provider is unavailable.

Fork revision `inside.13` simplifies the Telegram sign-in copy (#1715, PR #1750) in
`fork/packages/core/src/routes/inside-telegram-view.ts`: the loading, expired and consumed statuses,
the return action and the page title. Polling, the app handoff and the HTTPS fallback are unchanged.

Fork revision `inside.12` opens the automatic app handoff in a separate browsing context with
`noopener,noreferrer`. External-protocol handlers must not target and replace the waiting document.
If the browser blocks the automatic popup, the existing user-activated HTTPS fallback remains.
The browser regression models a handler that navigates the selected context, then verifies approval
completion in the preserved tab. This does not prove behavior in every embedded mobile browser.

Fork revision `inside.10` restores Telegram waiting after transient status failures and checks
approval immediately when the browser becomes active again. Requests do not overlap; waiting
is bounded by the interaction expiry and a five-minute browser budget during an outage.

Fork revision `inside.9` adds the automatic Telegram app handoff on the existing waiting page.
The HTTPS fallback and the app URI share one validator; polling and the browser-bound proof are
unchanged. The site starts this connector directly through the official SDK. Revision `inside.8`
is reserved by the independently prepared first-email attachment work (#1583).

Fork revision `inside.7` moves the fork to upstream `1.44.0` (#938); the learner access script keeps
its dynamic apps (CIMD) off. The
four Experience files and the issue #299 patches carry over unchanged in substance. Upstream 1.42
moved audit redaction from `koa-audit-log.ts` to `utils/sensitive-data.ts`; the issue #116 patch now
adds the same word-based key list there. Upstream masks with `******` instead of `[redacted]`, and
its redaction already runs on the final insert. The new
[`patches/issue-938-offline-access-consent.patch`](./patches/issue-938-offline-access-consent.patch)
lets a registered application opt into the dynamic-app compatibility that adds `prompt=consent` to an
`offline_access` request, through `customData.addConsentPromptForOfflineAccess: true`. The learner
public client uses it, so every MCP agent receives a refresh token. The image build runs the
patch's Jest test with the issue #116 test.

Fork revision `inside.6` keeps the Telegram action slot centered with Flexbox. Safari can paint only fragments of a newly inserted button in the former Grid slot; the native-browser reproduction and before/after evidence are in [#391 verification](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/verification/telegram-button-391.md). The button dimensions, loading animation and interaction stay unchanged.

Fork revision `inside.5` bounds each browser status request to eight seconds and retries interrupted loading; Chromium and narrow WebKit exercise the same presentation. The timeout includes response-body reading.

Fork revision `inside.4` integrates the Telegram confirmation screen from #303. The identity-owned
presentation in `fork/packages/core/src/routes/inside-telegram-view.ts` renders both the Logto route
and the Storybook fixture adapter (`Patterns/Identity/Telegram sign-in`). Polling, connector
sessions and the callback remain on the existing identity origin.

The generated `inside-telegram-theme.ts` embeds the current Platform light tokens and the pinned
Manrope Latin/Cyrillic fonts so the identity origin needs no third-party font request. After a
foundation or font update run `node scripts/telegram-sign-in-theme.mjs`; the tooling test rejects
drift. Its inputs are `apps/web/app/globals.css` and the installed, lockfile-pinned font package.
Regenerate before building the isolated Logto Docker context. The Storybook adapter imports this
same presentation, while production has no dependency on the Storybook fixture.

Other appearance stays provider-configured. The Management API bootstrap owns the empty logo,
forced Russian language, Platform accent and light-mode settings; this keeps the source delta small
and reviewable. It also owns the line under the sign-in form (#658): only `privacyPolicyUrl` is set,
`agreeToTermsPolicy` is `Automatic` and the `ru` custom phrase says that the terms of use are
accepted right after sign-in, on the Platform first sign-in screen. A production identity instance
applies the same settings through its own Management API step.

## Updating the fork

1. Create a disposable checkout of the next Logto release and record its tag, commit and official
   image index digest.
2. Compare the four files above against `fork/`, reapply only the documented delta and copy the
   resulting complete files into this directory. Rebase the issue patch without fuzz and inspect
   every changed upstream source file.
3. Update `versions.json`, the `Dockerfile` base digest/labels, Compose image tags and the
   `alteration deploy` target together.
4. Run `node --test scripts/identity-proof-artifacts.test.mjs` and
   `pnpm identity:proof:build`. The image build runs upstream Experience typecheck and build.
5. Run `pnpm identity:proof:hardening`; it uses fresh disposable volumes and executes the
   concurrency, email outage, callback, refresh outage, single-Account and audit-redaction corpus.

## Production-hardening proof

Run the complete issue #116 gate from the repository root:

```bash
pnpm identity:proof:hardening
```

The isolated proof builds the pinned fork and asserts the exact 10-delivery/600-second recipient
cap under 12 parallel browser contexts, reload/back/new-browser bypass resistance, identical
generic Russian responses for unknown and existing Accounts, SMTP recovery, negative and replayed
callbacks, Logto refresh outage recovery, one
local `Account`, no Platform session table and redacted audit/runtime output. The SDK compatibility
checks (#992) also prove sign-out, denied Account access with an invalid refresh grant, and a public
learner MCP client's `offline_access` grant and refresh against this fork. An invalid refresh grant
currently yields `unavailable` and an empty 503
Account response; it never opens Account access. Recognizing the provider's real `invalid_grant`
error as a guest session is tracked separately in [#1005](https://github.com/sachkov-inside/platform/issues/1005).
The proof starts MCP on port 3502 and provisions its public client through the production learner-access module. The source findings,
proof matrix and known limits are recorded in
[`docs/research/issue-116-logto-throttling-proof.md`](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/research/issue-116-logto-throttling-proof.md).

The fork is not declared production-ready by this proof. DNS/TLS, credential custody, monitoring,
backup/restore, email deliverability, provider timeout ambiguity and release operations remain
production infrastructure gates.

## First email attachment

Fork `inside.8` adds authenticated, first-party `/api/my-account/first-email` read, `/api/my-account/first-email/start` and
`/api/my-account/first-email/confirm` routes. The [Account profile contract](../../../docs/specifications/account-profile-v1.md)
owns eligibility, proof ownership, collision/retry semantics and required Account Center/SMTP setup.
The existing `inside.7` changes remain included. The disposable API proof runs with
`python3 scripts/account-email-proof.py --image <built-image>` after building this Dockerfile.

Fork `inside.11` allows existing authenticated first-party sessions to use these routes without
renewing consent for the `email` scope. The same subject, field permissions, code verification
and first-attachment restrictions still apply.

Fork revision `inside.16` upgrades upstream to 1.46.0 (#2117), retaining the atomic message-rate
reservation and the new upstream blocked-decision cleanup. Fresh and existing databases apply
the 1.46.0 alterations. Production upgrades require a fresh backup and isolated recovery evidence.
