# Upstream notes

Observations about Archipelago (archy) made while packaging apps, kept here so
they can be offered to the maintainers. Each entry names the archy commit it was
checked against.

## Rebase onto v2.1.34 (archy `f40a28e`)

The patch stack now targets `v2.1.34` and holds 41 patches instead of 47. Patch
numbers in older entries refer to the stack of their own time.

Dropped, because upstream now does the same thing or removed the code involved
(old numbers):

- 0017, DOMPurify 3.4.17: upstream's lock file has that version.
- 0019, App Store cache key: the store no longer keeps its catalogue between
  visits, so there is no stale copy to invalidate.
- 0040, managed app login from a signer session: upstream has the same change.
- 0041, linked-signer exception to fresh password proof: upstream no longer
  lists `identity.nostr-sign` or `node.nostr-sign` among the calls needing it.
- 0043 and 0044, linked identities in the launcher's Ed25519 handoff: upstream
  replaced that handoff with `identity.app-login`, offered only to its own apps.

Reduced:

- 0042 only lists our four apps so that they appear under My Apps. Upstream
  fixed the credential prompt on launch itself.
- 0045 adds our native apps to the identity picker and refuses to sign before
  one is chosen. They receive the public key and name, never a generic proof.
- 0032 no longer touches the store catalogue.

Release changes that affect packaging:

- Downloads moved to `pliki.archipelago.builders`; `ARCHY_ASSETS` in `PINS`.
- The signed frontend asset now carries two inputs that are not in Git: the
  image verifier (`cosign-native.sh`, a native binary despite its name) and the
  Debian prerequisite packages. `stage-runtime-payload.py` keeps both and checks
  them against the hashes in the pinned source.
- The daemon refuses to verify images unless the verifier, its key and every
  directory above them belong to root, so `install-lite.sh` leaves
  `/opt/archipelago/scripts` with root as upstream's installer does.
- The verifier differs by architecture and `image_verify.rs` pins a hash for
  each. Our single dashboard bundle carries the x86-64 one, so an arm64 node on it
  refuses any image that declares a signature. Upstream signs a separate arm64
  release (`manifest-arm64.json`, `archipelago-frontend-2.1.34-aarch64.tar.gz`).
  Until we build a second bundle from it, `backend-arm64.yml` builds the arm64
  backend for review but does not publish it.
- `scripts/first-boot-secrets.sh` is now a file of its own instead of a block
  inside the ISO recipe. The lite installer's bundle copies it from there.

Changed behaviour:

- An app's `identity.nostr-sign` needs the owner's session, the dashboard's own
  origin and the dashboard's consent prompt, but no longer a password each time.
  Generic `identity.sign`, key export and spending still need a fresh password.

## Port guards out of date in v2.1.34 (archy `f40a28e`)

`gate_open_ports_are_all_accounted_for` and
`unauthenticated_ports_are_all_accounted_for` in `core/container/src/manifest.rs`
fail on an unpatched checkout. The release added `listings-relay` (18181, gate
open) and the nine `knock-knock` decoy listeners without adding them to the
reviewed lists. `backend.yml` leaves the two tests out until upstream updates
the lists; accepting those ports is upstream's decision, so we do not patch it.

## Beta 2 rebasing (archy `5aac0d2`)

The active patch stack now targets `v2.1.0-beta.2`. Patch numbers below are
historical references for their named alpha revisions. See
[the beta preparation and recovery record](archy-beta2-upgrade.md) for current
compatibility evidence, unresolved gates and the mapping of integrated work.
Old qualification notes retained inside patches do not establish beta acceptance.

## Spry must select an identity before signing (archy `5aac0d2`)

Spry did not open the identity picker on first launch and its sign-in fell back
to `node.nostr-sign`, requesting fresh password proof for the appliance key.
Patch 0045 adds Spry and the other native apps to App Session's identity-aware
set so first launch offers a selection. Their Nostr bridge now refuses node
signing when no identity is selected instead of silently using the appliance
key. Existing linked/local signing and non-identity-aware app behavior remain.
Regressions cover first-launch selection and the no-fallback boundary.

## Linked identities across every app identity injector (archy `5aac0d2`)

Patch 0043 resolved legacy origins only in the overlay injector and only for
four app IDs. A second App Session injector still called Ed25519 `identity.sign`
for linked identities. Patch 0044 applies the correct rule in both injectors: a
linked identity has no node-local Ed25519 private key, so the dashboard sends
its public fields without claiming an Ed25519 proof and lets the app's actual
full Nostr event go to the linked signer. Legacy origins are resolved with
authenticated `identity.get`; explicit local identities retain their existing
proof. Regressions cover both injectors and legacy linked storage.

## Legacy linked-identity storage in native apps (archy `5aac0d2`)

Native app identity selections saved before the `origin` field existed have no
way for the launcher to distinguish a linked identity from a local one. Patch
0043 resolves those legacy selections with authenticated `identity.get` before
choosing the signing path. A confirmed linked identity uses the native Nostr
handoff and the corrected origin is written back to storage; it no longer falls
into the impossible Ed25519 `identity.sign` password prompt. Explicit local
identities retain their existing proof. The regression covers a legacy linked
selection with no origin field alongside the existing linked and local controls.

## Native app launch preflight and My Apps tabs (archy `5aac0d2`)

The legacy Apps and icon-grid launchers requested `package.credentials-authorize`
for every app before launch. For native apps this turned an ordinary launch into
an unrelated credential-export password prompt. Patch 0042 limits that preflight
to the existing managed interstitials and Qortal, whose API-key flow is retained.
KithMoot Node, Spry, Wildbloom and Wildbloom Node now launch directly through the
existing session gate. It also adds those apps to the generated launcher-title
map so their declared UIs remain under My Apps instead of Web. Explicit credential
display/export still requires fresh password proof. Regressions cover the native
launch without a credential RPC, Qortal and managed-login prompt compatibility,
and all four My Apps classifications.

## Native app authentication with a linked signer (archy `5aac0d2`)

Beta2 still requires fresh password proof for `identity.nostr-sign`, even when
the selected identity's NIP-46 signer is about to receive and approve the exact
full event. Its generic launcher also attempts an Ed25519 `identity.sign` proof
for linked identities although their private keys are not on the node. Patch
0041 lets native Nostr apps (Wildbloom, Wildbloom Node, Spry and KithMoot Node)
receive the linked public identity without that impossible generic proof. The
app's actual full-event signing request then goes to the linked signer, whose
verified response is the fresh proof. The backend requires a valid session, an
explicit linked identity and a full event. Local identities, raw hashes, generic
`identity.sign`, credential displays/exports and all other sensitive operations
retain their existing password grants. Regressions cover those boundaries and
the KithMoot/local identity handoffs.

## Managed app login from a signer session (archy `5aac0d2`)

Beta2 requires fresh password proof before `package.credentials-authorize`,
including ordinary managed UI logins. A linked signer can establish an admin
session but cannot satisfy that second password prompt, so File Browser's
launch interstitial cannot proceed. Patch 0040 adopts current upstream's narrow
managed-login exemption for File Browser, Datum, PhotoPrism, Grafana and
Portainer. The existing owner-session, CSRF, dashboard-origin and one-use
app/session-bound capability checks remain. Qortal, unknown apps, key exports,
security changes and funds operations retain fresh proof. The regressions cover
all five managed apps, those negative boundaries, invalid sessions/CSRF/origins,
capability session binding and single-use redemption.

## Manifest lifecycle controls on Docker (archy `7f0318c`)

The production orchestrator already selects Docker from the node configuration,
but the package RPC layer still probes Podman during failed-install cleanup and
uninstall. Start, Stop and Restart also use a fixed list of single-container
apps, so a newly packaged manifest can fall back to legacy Podman operations.

`0028-manifest-app-runtime-controls.patch` routes known single-app manifests
through the existing orchestrator and uses the explicitly configured Docker
runtime for those two probes. Stack ordering and the legacy Auto/Podman fallback
are retained. This is an app-manager integration fix, without a Spry dependency
or a second container runtime implementation. The disposable Debian host fixture
exercises the real install, Stop, Start, Restart and uninstall RPCs.

`0029-docker-no-new-privileges.patch` also makes Docker honour the manifest's
existing `no_new_privileges` setting. The host fixture checks the actual
container's capabilities, root filesystem, memory limit and security option.

`0031-docker-create-without-podman.patch` guards the pre-create Podman socket
repair by the selected runtime. Without that guard a real Docker installation
stops before creating its container, despite the runtime adapter being correct.

`0033-host-network-readiness-and-spry-rule.patch` probes the node's own primary
IPv4 address as well as loopback for host-network containers. Spry's TURN and
TLS listeners bind that address, so loopback alone incorrectly marks a working
installation as failed. Each connection attempt and the total wait are bounded;
the socket test checks a closed address and a subsequent reachable address.
The orchestrator install path also installs Spry's existing fixed mesh rule,
as the legacy path already does. The installed-host fixture checks both the
drop-in and the live nftables rule before exercising dashboard lifecycle RPCs.

## Configured relays through NIP-07 (archy `7f0318c`)

The signer bridge implements `getRelays` with an empty object. Apps cannot use
the node's configured relay list, so Spry pairing stops even on a node with
enabled relays. `0030-nip07-configured-relays.patch` reads `nostr.list-relays`
through the existing authenticated dashboard RPC and returns enabled entries
in NIP-07 form. It adds no relay defaults and keeps an explicitly empty list
empty. The same bridge serves dashboard frames and detached signer tabs.
Its tests cover enabled/disabled relays, an empty list and lookup failure.

`0032-dashboard-dompurify-3.4.17.patch` raises the existing DOMPurify dependency
and lock from 3.4.16 to 3.4.17. The patched version clears the production npm
audit findings; see the [maintainer's advisory](https://github.com/cure53/DOMPurify/security/advisories/GHSA-cg2g-xh64-v4q7).

The fixture waits for startup recovery's existing lifecycle lock before making
an install request and supplies the catalogue's image field. HTTP readiness
alone precedes completion of startup recovery; an asynchronous install response
alone does not prove an installation succeeded.

## Node Nostr public key file name (archy `6d5f3ff`)

`read_nostr_pubkey_hex` in `core/archipelago/src/api/rpc/package/config.rs`
(~line 663) reads `identity/nostr_pub`, the file written by
`nostr_discovery::load_or_create_nostr_keys`. The seed paths in
`core/archipelago/src/api/rpc/seed_rpc.rs` (~lines 145 and 265) write the
derived key to `identity/nostr_pubkey` instead, alongside `nostr_secret`. Read
errors fall back to an empty string.

As a result, after a seed restore or seed generation the function can return
either the previous key (if an older `nostr_pub` remains) or an empty string (if
none exists). Neither matches the key the node actually signs with.

The `{{NODE_IDENTITY_PUBKEYS}}` placeholder in
`upstream/patches/0001-feat-add-NODE_IDENTITY_PUBKEYS-derived-env-placeholder.patch`
does not depend on this function, nor on the node's discovery key at all. It
reads the Nostr keys stored with the identities in `identities/`, the records
`identity.list` returns, and keeps only those `NostrIdentityPicker.vue` offers
to apps.

## App signing uses identities, not the discovery key (archy `6d5f3ff`)

An app's NIP-07 requests go through the dashboard bridge, which signs with
`identity.nostr-sign` and the identity the user picked
(`neode-ui/src/views/appSession/useNostrBridge.ts:154`). The picker hides the
node identity (`neode-ui/src/components/NostrIdentityPicker.vue:156-162`). The
node's discovery key, which `node.nostr-pubkey` reports, is therefore never what
signs an app's events once an identity is picked. Our first placeholder,
`{{NODE_NOSTR_PUBKEY}}`, injected that discovery key, and on a real node no
upload signed through the bridge could match it. The patch now injects every
identity the picker offers.

## Running the backend tests in CI (archy `6d5f3ff`)

Our backend workflow runs both crates' tests with plain `cargo test` (default
features). Archy's `.github/workflows/ci.yml` does the same
(`cargo test --all-features`), and on a hosted Ubuntu runner that fails five
install and manifest-file tests in `container::prod_orchestrator`. They create
paths under `/var/lib/archipelago` and report that host-operation tests require
`scripts/test-backend-isolated.sh`. Our plain run skips those five, and a
second step runs only them through archy's harness, which gives them a private
`/var/lib/archipelago`:

- `install_applies_data_uid_chown_before_create`
- `install_resolves_derived_and_secret_env_before_create`
- `install_writes_manifest_generated_files_before_create`
- `manifest_generated_files_can_overwrite_when_declared`
- `manifest_generated_files_do_not_overwrite_by_default`

We do not run the whole suite through the harness because some tests read the
repository's real `apps/*/manifest.yml` files. They find them at runtime through
`CARGO_MANIFEST_DIR`, which `cargo test` sets but the harness does not, since it
runs the test binary directly. Its working directory is `core`, so the relative
`apps` fallback finds nothing either. Under the harness these six tests in the
`archipelago` crate fail, although they pass under plain `cargo test`:

- `api::rpc::package::dependencies::tests::manifest_declared_archival_bitcoin_covers_a_new_app_without_a_code_change`
- `api::rpc::package::dependencies::tests::mempool_api_is_directly_installable_and_covered_by_the_archival_gate`
- `api::rpc::package::runtime::tests::runtime_host_ports_are_manifest_derived_for_public_apps`
- `appgate::identity::tests::real_manifests_classify_into_both_sets`
- `appgate::identity::tests::relay_port_list_respects_local_and_gated_declarations`
- `appgate::identity::tests::reproduced_open_ports_are_now_gated`

The lookups are `manifest_apps_dirs` in `core/archipelago/src/api/rpc/package/runtime.rs`
(~line 1811) and `apps_dirs` in `core/archipelago/src/appgate/identity.rs`
(~line 115). The `lan_address` tests in `archipelago-container` behave the same
way through `manifest_apps_dirs` in `core/container/src/podman_client.rs`
(~line 989). These are production lookups, so a compile-time `env!` would be
the wrong fix. In the harness, `--setenv=CARGO_MANIFEST_DIR=$REPO/core/<package>`
would cover both crates. `--setenv=ARCHIPELAGO_APPS_DIR=$REPO/apps` would also
work for the `archipelago` crate, whose two lookups check that variable first.

Two tests are skipped in our workflow. Neither touches the code our patch
changes.

- `container::quadlet::tests::actual_quadlet_generator_stops_before_forced_removal`
  runs the host's real quadlet generator. Ubuntu 24.04 ships Podman 4.9, whose
  generator rejects the `StopTimeout` key. Archipelago targets Debian 13 with
  Podman 5, where the key is supported, so the test is correct for its target
  and simply needs a newer Podman than the runner has.
- `container::prod_orchestrator::tests::reconcile_wallet_start_precedes_unrelated_failed_image_pull`
  starts `lnd` through `reconcile_all`. LND's pre-start hook reads
  `bitcoin-rpc-password` from the orchestrator's `secrets_dir` and writes
  `lnd.conf` under `lnd_paths`. The test does not redirect either, so both
  resolve to `/var/lib/archipelago/...`. The secret is absent on a CI host and
  in the harness's empty private `/var/lib/archipelago`, so `lnd` is never
  started and the test's `start_container:lnd` lookup finds nothing. Setting
  `set_secrets_dir` (with a seeded password) and `set_lnd_paths` to temporary
  directories, as the test around line 7681 does, would likely make it
  self-contained.

## Boot reconcile on a node without the BTCPay stack (archy `6d5f3ff`)

On a fresh node that has never installed BTCPay, every boot reconcile pass
(every 30 seconds) logs three `ERROR … reconcile failed` lines and ends with
`reconcile pass completed with failures ok=59 failed=3`:

```
reconcile failed app_id=btcpay-server error=resolving secret_env for btcpay-server
from /var/lib/archipelago/secrets: Invalid manifest: required secret
'btcpay-db-password' is missing …
```

The same happens for `archy-btcpay-db` and `archy-nbxplorer`. Nothing is
created; the containers stay absent, as intended. The noise comes from the
order of operations in `ensure_running_with_mode`
(`core/archipelago/src/container/prod_orchestrator.rs`, ~line 2264). It calls
`ensure_app_secrets` and `resolve_dynamic_env`, which resolves `secret_env`,
before it looks for the container. The `ExistingOnly` rule that leaves an
absent, non-baseline app alone (~line 2735) is only reached afterwards. A
missing secret for an app that is not installed is therefore reported as a
reconcile failure. Checking for an absent container in `ExistingOnly` mode
before resolving secrets would make a clean node report `failed=0`, and real
failures easier to spot.

## Renaming a node replaces the CA-issued certificate (archy `6d5f3ff`)

`setup-node-ca.sh` issues the leaf certificate from the node's own CA, with
every global address as a SAN, so one installed CA covers the dashboard and
every app port. A later `server.set-name` calls `regenerate_tls_cert`
(`core/archipelago/src/api/rpc/system/handlers.rs`, ~line 845). Through
`TlsMaterial::stage_validate_and_swap` (~line 702) that mints a **self-signed**
leaf whose SAN is only `DNS:<name>`, `DNS:<name>.local`, `DNS:localhost` and
`IP:127.0.0.1`. After a rename, the node therefore serves a certificate that
the installed CA does not vouch for, and that does not name the node's IP
addresses. Cross-origin requests to `https://<ip>:<app-port>` then fail until
someone runs `system.node-ca.generate` (Settings → Node certificate), which
re-runs `setup-node-ca.sh`. Having the rename path reissue through
`setup-node-ca.sh` whenever a node CA exists would keep the two producers in
step.

## Sideloaded manifests live inside the frontend payload (archy `6d5f3ff`)

An app that is not in a registry catalogue can be installed by placing its
manifest under `/opt/archipelago/web-ui/archipelago-runtime/apps/<id>/`. On
every start, `run_runtime_assets` (`core/archipelago/src/bootstrap.rs`, ~line
384) replaces `/opt/archipelago/apps` with that directory, and the orchestrator
loads manifests only afterwards (`core/archipelago/src/main.rs`, ~lines 261 and
299). Writing to `/opt/archipelago/apps` directly does not survive a restart.

The runtime directory is part of the frontend archive. An OTA frontend update
swaps `/opt/archipelago/web-ui` for the new archive's contents
(`core/archipelago/src/update.rs`, ~lines 1700–1811), and the next start then
replaces `/opt/archipelago/apps` from the new payload. A sideloaded manifest
would therefore disappear after an update, leaving an installed app with no
manifest for the orchestrator to manage. A separate local manifests directory,
merged at load time like the registry overlay, would give developers and
operators a sideload path that outlives updates.

## The test RPC helper exposes the password in argv (archy `6d5f3ff`)

`rpc_login` in `tests/lifecycle/lib/rpc.bash` builds the `auth.login` body by
splicing `$ARCHY_PASSWORD` into a JSON string and passes it to curl with
`--data-raw`. The password is therefore in curl's argument list, readable by any
local user through `ps` or `/proc/<pid>/cmdline` while the request runs. A
password containing `"` or `\` also produces invalid JSON, so the login fails.
Building the body with jq from stdin and sending it on curl's stdin avoids both:

```bash
printf '%s' "$ARCHY_PASSWORD" \
  | jq -Rsc '{jsonrpc:"2.0",method:"auth.login",params:{password:.},id:1}' \
  | curl -sk -D "$headers" -X POST "${ARCHY_BASE_URL}/rpc/v1" \
      -H 'Content-Type: application/json' --data-binary @-
```

(`jq -n --arg p "$ARCHY_PASSWORD"` fixes the escaping but moves the password
into jq's argument list instead.) Our scripts use this form in
`scripts/lib/archy-login.bash` and keep the helper's session-file format, so
`rpc_call` works unchanged afterwards.

## `post_install` hooks are not re-applied when a container is recreated (archy `6d5f3ff`)

`hooks::run_post_install` (`core/archipelago/src/container/hooks.rs`, ~line
62) has one caller, `install_fresh`
(`core/archipelago/src/container/prod_orchestrator.rs`, ~line 2908), and its
doc comment says as much: the hooks run only when the install path creates a
fresh container. The other ways a container comes back do not call it:

- The health monitor's `restart_container`
  (`core/archipelago/src/health_monitor.rs`, ~line 731, called at ~line 1130)
  runs `podman restart` (or `start`) on the container directly.
- The orchestrator's `restart` (`prod_orchestrator.rs`, ~line 4804) calls
  `quadlet::restart_service` (`core/archipelago/src/container/quadlet.rs`,
  ~line 784) and then `run_post_start_hooks` (~line 2951), which handles a few
  built-in apps by id.

Quadlet renders `podman run … --rm` under `Restart=always` (`quadlet.rs`,
~lines 76–100 and 542), and the unit on our node also ran with `--replace`, so
a stopped container is deleted and
systemd starts a new one from the image. Anything a `post_install` step wrote
into the container is gone after that. We saw this on a node: the health
monitor logged `Auto-restarting unhealthy container: wildbloom … attempt
3/10`, and afterwards the `/nostr-provider.js` placed by `copy_from_host` was
missing, so the app had no `window.nostr`.

IndeeHub avoids the problem by baking the provider into its image and keeping
the hooks as an idempotent refresh (`apps/indeedhub/manifest.yml`, ~lines
60–75). We now do the same for Wildbloom. Running `run_post_install` (or a
subset of idempotent steps such as `copy_from_host`) after a quadlet restart or
recreation would make the hooks dependable for apps that do not bake.

## Gated sideloaded apps get an `http://` frame on an HTTPS dashboard (archy `6d5f3ff`)

The dashboard decides whether an app frame uses https or http from the signed
catalogue only. `portAuth` (`neode-ui/src/views/discover/curatedApps.ts`, ~line
143) reads the port's `auth` from the catalogue's embedded manifests and
returns `null` for an app the catalogue does not list.
`appPortIsGateFronted` (`neode-ui/src/views/appSession/appSessionConfig.ts`,
~line 86) is therefore false for such an app (apart from the
`PRE_CATALOG_GATED_PORTS` entry for `archipelago-source`), and `resolveAppUrl`
(~line 170) leaves the backend's `http://` runtime URL as it is.

A sideloaded app whose manifest declares `auth: gated` is still fronted by the
app gate, which serves TLS on that port. The backend knows this:
`build_port_map` (`core/archipelago/src/appgate/identity.rs`, ~line 157)
classifies the catalogue's manifests and then the installed ones from
`/opt/archipelago/apps`. On a dashboard served over HTTPS the browser blocks the
`http://` frame as mixed content, and the app session stays on "is starting…".

Taking the port's auth from the installed manifest, for example by having the
backend report it alongside the runtime URL, would give sideloaded and
not-yet-catalogued apps the same https frame as catalogued ones.

Patches 0008 and 0009 do this. The backend reports the launch port's declared
auth as `lan-port-auth` on the app's main interface address, from the same
classification `build_port_map` uses, and the dashboard falls back to it only
when the catalogue has no answer for the app.

## A factory reset leaves apps unable to start until `archy-net` is recreated (archy `6d5f3ff`)

`handle_system_factory_reset` (`core/archipelago/src/api/rpc/system/handlers.rs`,
~line 897) removes every container and then runs `podman system prune -af`,
which also deletes networks no container is using, `archy-net` among them. It
wipes the data directory but not the Quadlet units in
`~archipelago/.config/containers/systemd/`, which keep `Network=archy-net` (on
our node: `filebrowser`, `wildbloom`, `wildbloom-node`).

The orchestrator only creates the network in `install_fresh` and
`render_file_placeholders` (`ensure_container_network`,
`core/archipelago/src/container/prod_orchestrator.rs`, ~line 3326). `start`,
`restart` and the reconcile pass don't, so after a reset any app started from a
surviving unit fails until someone runs `podman network create archy-net` as
the `archipelago` user. Either keeping `archy-net` through the prune (prune
images and volumes only), removing the Quadlet units along with the containers,
or calling `ensure_container_network` before starting a unit would avoid it.

## A round-trip test that fails about 2 runs in 256 (archy `6d5f3ff`)

`seal_open_round_trips` (`core/archipelago/src/storage_crypto.rs`, lines
91-98) asserts `!is_plaintext_json(&sealed)` (line 95). `is_plaintext_json`
(line 81) is true when the first byte is `{` or `[`, and the first bytes of
`seal`'s output are a random nonce (the test itself slices at `sealed[12..]`).
Two of the 256 possible first bytes qualify, so about 1 run in 128 fails
whatever the code does. We saw it once in our CI, and it passed on re-run.
Checking the ciphertext after the nonce (`&sealed[12..]`), or asserting that
`sealed` differs from the plaintext, would remove the dependence on the random
byte. The negated assertion at line 113 has the same shape.

## The app NIP-07 provider requests a NIP-98 login in every app (archy `6d5f3ff`)

When the user picks an identity, the dashboard posts an `archipelago:identity`
message to the app frame (`neode-ui/src/views/appSession/useAppIdentity.ts`,
`sendIdentity`, line 43). The provider's listener for it
(`neode-ui/public/nostr-provider.js`, lines 372-382) calls `doNip98Auth`
(line 315) 1.5 seconds later unless a session token is already stored. That
function probes `/api/nostr-auth/health` on the app's origin, accepts any
`response.ok` (lines 318-320), and then asks the signer for a kind 27235 event
(line 327). The user therefore sees a second consent prompt for a login that
only apps with that endpoint can use.

The opt-out exists: a `data-no-nip98` attribute on the provider's script tag
(line 15). It has to be set by whoever injects the script, and apps that merely
copy the provider do not know to. The health probe can also pass for an app
that answers unknown paths with a catch-all page (we have not checked which
way it passed for ours). Making the login opt-in, so that an
app declares support (for example through a manifest field or the attribute's
opposite), would stop apps without the endpoint showing the extra prompt.
Checking that the health response is the expected JSON would be a smaller
step.

## Identity picker hint names the wrong place (archy `6d5f3ff`)

The empty state in `neode-ui/src/components/NostrIdentityPicker.vue` (line 50)
says "Create one in Settings → Credentials". Identities are created from the
Web5 page: `Web5.vue` (line 66) mounts `Web5Identities`, whose "Create
Identity" dialog is at `neode-ui/src/views/web5/Web5Identities.vue` (line
228). `Settings.vue` has no credentials entry, and the `credentials` route
(`neode-ui/src/router/index.ts`, line 221) is the verifiable-credentials page
under `web5/`. Pointing the hint at Web5 → Identities would send a first-time
user to the right page.

## Signing calls give up before a button-press signer can answer (archy `6d5f3ff`)

The dashboard's RPC client (`neode-ui/src/api/rpc-client.ts`, `callInner`)
defaults to a 15 s timeout and up to three attempts, and the NIP-07 bridge
(`neode-ui/src/views/appSession/useNostrBridge.ts`, ~line 154) calls
`identity.nostr-sign` with those defaults. That suits keys held on the node.
For an identity whose key is in a remote NIP-46 signer that waits for a human
tap (patches `0003`–`0005`), each retry is a fresh request, so a slow approval
could raise up to three prompts on the device, and the app sees "Request
timeout" after about 47 s. The patches de-duplicate retries on the backend (a
retry joins the request already in flight, or gets its result for 60 s), so
the device sees one prompt. A denial that lands between two retries is not
cached, so the next retry asks again. The frontend would still do better to
pass `timeout: 90000` and `maxRetries: 1` for the sign and encrypt/decrypt
calls on linked identities.

## Linking a remote signer has no dashboard UI yet (archy `6d5f3ff`)

Patches `0003`–`0005` implement Phase 3 of `docs/nostr-identity-import-plan.md`
(NIP-46 "linked" identities) in the backend only: `identity.link-nip46`
(`bunker://`) and `identity.link-nostrconnect-start` / `-finish`
(`nostrconnect://`, the "flow B" of `docs/nostr-signer-login-research.md`).
Here they are driven by `scripts/link-signer.sh`. The plan's "Add existing"
modal on `Web5Identities.vue` would be the natural home: a paste box for
`bunker://`, and a QR code for `nostrconnect://` with the finish call polled
underneath. `identity.list` already reports `origin: "linked"` and the
signer's public details, which an origin badge could use.

## New identities reach running apps only on restart (archy `6d5f3ff`)

When an identity is added, the backend re-renders the quadlet units of apps
whose manifests template `{{NODE_IDENTITY_PUBKEYS}}` (patch `0001`), but a
running container keeps the environment it started with until the app is
restarted (`package.restart`, the dashboard's Restart button). Restarting
affected apps when the rendered value changes, or noting it in the identity
screens, would save users a step.

## Installed apps all report author "Archipelago" (archy `7abd04a`, v1.9.0-alpha)

`DockerPackageScanner` builds each installed app's manifest with
`author: Some("Archipelago")` and `license: "MIT"` written in, whatever the
app's `manifest.yml` declares under `metadata`. The app details sidebar
(`AppSidebar.vue`) shows that author, so Wildbloom, whose manifest says
`author: ForgeSworn`, is credited to the node OS. The scanner already reads
the manifest's `metadata` block for the icon (`real_manifest_metadata`).
Patch `0016` reads `author` and `license` from it too, keeping the old values
as fallbacks.

Upstream main has since read the licence from the manifest (`49703d7e`,
6 Oct), leaving it empty when undeclared rather than claiming MIT; author is
still hard-coded there. The author fix was rebuilt for upstream on top of
that (`apply_manifest_value` reads `metadata.author`) and goes as an ngit
proposal. At the next `ARCHY_REF` bump past `49703d7e`, drop `0016`.

## Encrypted message and mesh contact stores can be read as plaintext (archy `7abd04a`, v1.9.0-alpha)

`storage_crypto` writes `nonce ‖ ciphertext` with a random 12-byte nonce,
and the two stores that use it (`node_message.rs`, the chat message store,
and `load_mesh_contacts` in `mesh/mod.rs`) decide whether a file is legacy
plaintext by its first byte alone: `{` or `[` means plaintext. The nonce's
first byte is one of those in 2 of every 256 saves. On the next start that
file is handed to `serde_json` as plaintext, fails to parse, and the store
loads empty; the next save then overwrites the file. The message store
also re-saves at once, because it believes it has just migrated a plaintext
file. `storage_crypto::tests::seal_open_round_trips` asserts the same
first-byte rule, so it fails about once in 128 runs (it failed our CI on
9 Oct). Patch `0017` adds `storage_crypto::open_stored`, which tries the
key first and accepts plaintext only if it also parses as JSON, so the
on-disk format is unchanged. Both stores now load through it.

Upstream main fixed this independently (`053f03be`, 5 Oct): `is_plaintext_json`
now accepts a file only if the whole of it parses as JSON. Not proposed;
drop `0017` at the next `ARCHY_REF` bump past `053f03be`.

## Install port probe with a published UDP and TCP port (archy `7abd04a`)

After the orchestrator installs an app, `ensure_host_port_listener`
(`core/archipelago/src/api/rpc/package/install.rs`, ~line 2109) is called with no
runtime ports. It falls back to `published_host_port` (~line 2167), which takes the
first parseable line of `podman port <container>` and TCP-connects to it on
127.0.0.1. If that probe fails it restarts the container, waits, and then returns an
error, so `package.install` fails although the container is running.

For an app that publishes both a TCP and a UDP port, which line comes first is not
stable. Podman's `ParsePortMapping` (`pkg/specgen/generate/ports.go`, v5.4.2) groups
the mappings as host IP, then protocol, in Go maps and ranges over them to build the
list it stores, so the order differs from one container create to the next. Half the
installs would probe the UDP port with a TCP connect and fail. The other probe in the
orchestrator, `wait_for_manifest_host_ports`, already skips non-TCP ports for this
reason; `published_host_port` should skip lines ending in `/udp` or `/sctp` too (or
the caller should pass the manifest's first TCP host port as `runtime_ports`).

A second fault sits behind the first. The repair restarts the container with a bare
`podman restart`. The container runs `--rm` under a Quadlet unit, so that restart
races the unit's own stop and remove: the new network helper (pasta) can start while
the old one still holds the port and fail with "Address already in use", and systemd
then restarts the unit anyway. A failed probe therefore turns into a failed install
("INSTALL REPAIR ... host port N missing", then "INSTALL FAIL ... pasta failed").
Restarting through the unit (`quadlet::restart_service("<name>.service")`, which stops
the unit, waits while it is `deactivating` or `activating`, then starts it, retrying the
start once) does not race.

Both faults are still present at archy `7f0318c` (v1.9.1-alpha) and on upstream main
(`fcc18b3`). We carry the fix as `upstream/patches/0034-*`, checked against `7f0318c`
with 0003-0033 applied. It does two things. `published_host_port` now goes through
`first_tcp_host_port`, which takes the host port of the first `/tcp` line only (with a
unit test for either order, UDP only, an IPv6 host side and empty output). And the
repair restarts through the Quadlet unit when `quadlet::unit_exists(<container>)`,
falling back to `podman restart` for a container with no unit. Upstream could take
the same change, or pass the manifest's first TCP host port down instead.

`apps/ingle` sidesteps it with `network: host`: a host-network container has
no port mappings (podman drops them in `namespaces.go` for the host mode), so there is
no `podman port` line to probe.

## Re-staging a running app doesn't always apply the new image (seen 2026-10-22, stampede-keep)

Re-staging `stampede-keep` from `k1e-2` to `k1e-3` logged "Applying pending Quadlet runtime change" and restarted
the container on the new image. Re-staging `k1e-3` to `k1e-4` an hour later rewrote the Quadlet unit
(`Image=...:k1e-4`) and logged `INSTALL ORCH OK`, but never applied it: the old container kept running, and
stage-to-node.sh still reported `state=running`. `systemctl --user daemon-reload && systemctl --user restart
stampede-keep.service` (as `archipelago`) applied it. Suggest: after rewriting a Quadlet unit for a running app,
always apply it (or report the pending change), and have stage-to-node.sh check the running container's image
against the manifest's.

The image check is now in `scripts/stage-to-node.sh`: after the install, if the
running container's image is not the manifest's, it restarts the app with
`package.restart` and waits for a new container on the new image. The upstream
behaviour is unchanged. `sync_quadlet_unit` (`prod_orchestrator.rs`) restarts a
running app only for port, network alias, command, health or security drift,
and an image change alone logs "Quadlet metadata updated; operator restart will
apply it", so an image update outside the staged-update flow still needs a restart.

## Patches retired at v1.9.1-alpha (archy `7f0318c`)

`0016` and `0017` were dropped when `ARCHY_REF` moved to v1.9.1-alpha. The
release contains `49703d7e` and `053f03be`, and its `docker_packages.rs` now
reads both `metadata.license` and `metadata.author` from the manifest
(`manifest_presentation_reports_the_declared_author`), so neither half of
`0016` is still needed. The rest of the series was rebased onto the release;
the conflicts were with upstream's shared NIP-07 bridge (`useNostrBridge`, now
also used by the app launcher), the native consent origin check, the app gate's
`secure` flag on `serve_http`, and neighbouring additions to module lists.
