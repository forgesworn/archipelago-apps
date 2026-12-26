# Archipelago v2.1.34 review: dashboard update, storage selling, My Apps and the identity picker

> Maintainer must review and approve UI work on Settings → Storage & selling,
> Sales & customers (including refunds), My Apps, and the app session's identity
> picker and signing prompt before merging into core Archipelago or giving final
> core approval. ZAT pending.

The dashboard itself also moves from 2.1.0-beta.2 to upstream v2.1.34, so the
review covers how these screens sit in the new dashboard. Upstream's changelog
still marks 2.1.34 as "in qualification".

## Candidate

- Branch `feat/archy-2.1.34`, code under review `7cd9905dbeb0b1b666f34d3be5dd61df71e9ae96`.
- Upstream: `v2.1.34`, commit `f40a28e1570d1345385ab154590de71086783531`. Its
  release manifest signature verifies against the release key pinned in
  2.1.0-beta.2, and names that commit.
- 41 patches; patched source tree `5d441c06bda4f99101f7ef029da6e2930497c164`.
- **No review build is published yet.** The checks below used a local dashboard
  bundle, SHA-256
  `b5c1bf6666b5ef2e945da06976c330ac8509de8f1f4d106885edb2a22350b2fc`. Replace this
  entry with the CI artifacts and their digests before asking for a decision.

## Must be settled before merge

1. **Wildbloom's image does not build at the pinned commit.** The new signing
   provider needs image `0.0.1-ee21ed5-6`, but the build's `npm audit` step now
   rejects dependencies pinned at `ee21ed5`. Wildbloom `cf5b86b` passes the audit
   and this repository's full smoke test. Wildbloom's current `main` (`82c8a63`)
   passes the audit but fails the smoke test, which looks for wording since
   removed from the page. `WILDBLOOM_REF` is unchanged in this candidate.
2. **arm64 nodes need their own dashboard bundle.** v2.1.34 checks a
   native image verifier shipped in the bundle, with a different file for each
   architecture. We build one bundle, from the x86-64 release, so an arm64 node
   using it would refuse every app image that declares a signature. Upstream
   publishes a signed arm64 release with its own bundle. Either build a second
   bundle from that, or hold the arm64 backend at this version.

## What we change on screen

| Screen | Change against stock v2.1.34 |
| --- | --- |
| Settings → Storage & selling | Our screen, unchanged in design since frontend p14. Adds one entry to Settings and its search. |
| Sales & customers, refunds | Our screens, unchanged in design since p14. |
| My Apps | Wildbloom, Wildbloom Node, Spry and KithMoot Node are listed under My Apps, not Web. |
| Identity picker | Opens the first time one of those four apps is launched. The app receives the chosen public key and name only. |
| Signing prompt | Those apps cannot sign until an identity is chosen: approving a request without one fails. |

The App Store, app launcher and My Apps components are now stock. Patches that
changed them are gone, because upstream made the same fixes: see
[upstream notes](../../upstream-notes.md#rebase-onto-v2134-archy-f40a28e).

## Setup

Use a disposable node on v2.1.34 with the candidate backend and dashboard, and
Wildbloom, Wildbloom Node and Spry installed. Do not use an existing node: moving
one from 2.1.0-beta.2 has not been rehearsed. Create two node identities, and
link one remote signer if possible.

## Steps

| Screen | Steps | Expected result |
| --- | --- | --- |
| My Apps | Open **Apps → My Apps**, then **Web**. | The four apps appear under My Apps only. **Launch** opens them without asking for the node password. |
| Identity picker | Launch Wildbloom for the first time. | **Choose an identity** opens and names Wildbloom. |
| Picker, cancel | Choose **Cancel**, then try an action that signs, and approve it. | The prompt names **Node default identity**, then fails with "Choose an identity before signing". Nothing is signed. See the note below. |
| Picker, choose | Launch again, choose the second identity and authenticate. | Wildbloom shows that identity, then asks to sign event kind 27235: the provider's automatic sign-in, which Spry turns off. Relaunching does not open the picker again. |
| Signing prompt | Sign with the local identity, then with the linked signer. | The prompt names the chosen identity. The linked signer receives the full event to approve. |
| Signing, deny | Deny a request. | The app reports the refusal and stays usable. |
| Settings → Storage & selling | Open from Settings and from settings search. Save a draft, then **Review and apply**. | Saving a draft changes nothing on the node. Applying asks for confirmation and then shows the new state. |
| Sales & customers | Open **View sales & customers**, expand an order and open the refund form. | Orders, expiry dates and refund states are readable. Recording a refund sends no money. |

Check each at 390px and 1440px, with the sidebar open and closed.

**Wording to decide:** after **Cancel**, the signing prompt offers "Node default
identity" although approving it always fails. The behaviour is carried over from
the previous patches. Asking for an identity first would be clearer.

## Captures

Taken from the candidate source on a development server with a mock backend, not
from the release bundle above. Data is made up, app icons are placeholders and the
app behind the picker and prompt is a stub.

- My Apps: [1440px](my-apps-1440.png), [390px](my-apps-390.png)
- Identity picker: [1440px](picker-1440.png), [390px](picker-390.png)
- Signing prompt: [identity chosen](signing-prompt.png), [after Cancel](signing-after-cancel.png)
- Storage & selling: [desktop](storage-selling-desktop.png), [mobile](storage-selling-mobile.png)
- Sales & customers: [desktop](storage-sales-desktop.png), [mobile](storage-sales-mobile.png)
- Refund: [mobile](storage-refund-mobile.png)

## Checks completed

All run locally on 26 December 2026; CI has not run on this branch.

- Exported patches applied by the repository's scripts reproduce the reviewed
  source tree exactly.
- Dashboard: 3,247 unit tests pass. The release bundle builds with a full type
  check and passes upstream's archive and production-boundary checks.
- Storage settings browser acceptance passes on desktop and mobile.
- Daemon, on arm64 Linux in a container: 3,448 tests pass and 6 fail. Unpatched
  v2.1.34 fails the same 6 and passes 3,388. Three pass once ffmpeg, Python GI and
  a memory-backed data directory are present; three need hardware and kernel
  details the container does not expose.
- Container package: 138 pass and 3 fail; unpatched v2.1.34 fails the same 3. Two
  are upstream port-review lists that are out of date in v2.1.34. The third needs an
  executable `/tmp` and passes with one.
- Every test path the backend workflow names exists in the compiled test binaries.
- The real signing provider, in Chromium against the candidate dashboard with a mock
  backend: Wildbloom and Spry each receive the chosen key, sign with that identity
  only, and sign nothing after Cancel. Neither asks for a proof from the node's key.
- Spry's image builds on arm64, contains no Node runtime, and its relay passes 42
  socket tests.
- Node ingress: 22 pass. Python release, ingress and dashboard-guard tests pass.
- All four app manifests and the private node template pass the new parser.

## Not covered

- No installed node, fresh or existing, has run this candidate.
- No x86-64 build or test, and no release-mode backend build.
- No x86-64 build of the Wildbloom or Spry image.
- The packaged dashboard profile (`scripts/test-storage-settings-profile.sh`) and the
  Docker host test (`scripts/test-docker-host.sh`).
- The lite installer's root-owned helper directory has not been tried on a host. A
  node migration must keep the dashboard's runtime `scripts` directory root-owned
  too, or the daemon refuses the image verifier.
- Moving an existing node. `scripts/migrate-node.py` still targets 2.1.0-beta.2.
- Linked-signer signing has unit tests only.
