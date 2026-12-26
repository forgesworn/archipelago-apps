# Archipelago v2.1.34 review: dashboard update, storage selling, My Apps and the identity picker

> Maintainer must review and approve UI work on Settings → Storage & selling,
> Sales & customers (including refunds), My Apps, and the app session's identity
> picker and signing prompt before merging into core Archipelago or giving final
> core approval. ZAT pending.

The dashboard itself also moves from 2.1.0-beta.2 to upstream v2.1.34, so the
review covers how these screens sit in the new dashboard. Upstream's changelog
still marks 2.1.34 as "in qualification".

## Candidate

- Branch `feat/archy-2.1.34`, built from `db28594607f1fe9f3cec320cc980cbf49556f317`.
  Later commits change documents, workflows, tests and the lite installer, not what
  the dashboard or backend is built from.
- Upstream: `v2.1.34`, commit `f40a28e1570d1345385ab154590de71086783531`. Its
  release manifest signature verifies against the release key pinned in
  2.1.0-beta.2, and names that commit.
- 41 patches; patched source tree `5d441c06bda4f99101f7ef029da6e2930497c164`.
- Dashboard: artifact `frontend-review-db28594607f1fe9f3cec320cc980cbf49556f317` from
  [frontend run 51974546790](https://github.com/forgesworn/archipelago-apps/actions/runs/51974546790),
  `frontend.tar.gz` SHA-256
  `06c1e308b280f68038fa0ddff49c95d489715eadfa83d82354392ec1f294568e`.
- Backend: artifact `node-review-db28594607f1fe9f3cec320cc980cbf49556f317` from
  [backend run 51974546767](https://github.com/forgesworn/archipelago-apps/actions/runs/51974546767),
  `archipelago` SHA-256
  `2cfe122bad9e689f893549f9d254c6460fc3748d6d94e93e357b7be40d9dd551`.

The artifacts expire on 9 January 2027. Nothing is published as a release.

## Limits of this release

**x86-64 nodes only.** v2.1.34 checks an image verifier shipped in the dashboard
bundle, with a different file for each architecture, and we build only the x86-64
bundle. The arm64 backend is built for review and not published.

## What we change on screen

| Screen | Change against stock v2.1.34 |
| --- | --- |
| Settings → Storage & selling | Our screen, unchanged in design since frontend p14. Adds one entry to Settings and its search. |
| Sales & customers, refunds | Our screens, unchanged in design since p14. |
| My Apps | Wildbloom, Wildbloom Node, Spry and KithMoot Node are listed under My Apps, not Web. |
| Identity picker | Opens the first time one of those four apps is launched. The app receives the chosen public key and name only. |
| Signing prompt | Those apps cannot sign until an identity is chosen: approving a request without one fails. |

Upstream also changed when a password is needed. Approving an app's Nostr signing
request no longer asks for the node password each time; the logged-in session and the
prompt are enough. Exporting keys and spending still ask.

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
from the CI bundle above. Data is made up, app icons are placeholders and the
app behind the picker and prompt is a stub.

- My Apps: [1440px](my-apps-1440.png), [390px](my-apps-390.png)
- Identity picker: [1440px](picker-1440.png), [390px](picker-390.png)
- Signing prompt: [identity chosen](signing-prompt.png), [after Cancel](signing-after-cancel.png)
- Storage & selling: [desktop](storage-selling-desktop.png), [mobile](storage-selling-mobile.png)
- Sales & customers: [desktop](storage-sales-desktop.png), [mobile](storage-sales-mobile.png)
- Refund: [mobile](storage-refund-mobile.png)

## Checks completed

CI, on x86-64 unless stated:

- Daemon: 3,447 tests pass in the main run and none fail; upstream marks 33 as ignored.
  Seven more run separately and pass. CI already left one out before this branch
  (`reconcile_wallet_start_precedes_unrelated_failed_image_pull`); it passes locally.
- Container package: 139 pass. Two upstream port-review lists are left out because
  they are out of date in v2.1.34 and fail there unpatched.
- Node ingress and host-operation tests, and the packaged dashboard profile, pass.
- The dashboard bundle builds with a full type check, passes upstream's archive and
  production-boundary checks, and passes the storage settings browser acceptance.
- Wildbloom, Wildbloom Node and Spry images build and pass their tests on x86-64 and
  arm64. The arm64 backend builds and starts.
- Fresh Debian 13 host with Docker
  ([run 51981493961](https://github.com/forgesworn/archipelago-apps/actions/runs/51981493961)):
  the lite installer finishes, Spry installs, stops, starts, restarts and uninstalls
  through the dashboard's RPC, app signing is refused from an unrelated website, and
  generic signing still needs a fresh password. The first run of this test failed: the
  installer's bundle had an empty first-boot script, now fixed.

Run locally, on a bundle whose contents match CI's apart from the Wildbloom image tag:

- All 3,247 dashboard unit tests pass.
- The real signing provider, in Chromium against the candidate dashboard with a mock
  backend: Wildbloom and Spry each receive the chosen key, sign with that identity
  only, and sign nothing after Cancel. Neither asks for a proof from the node's key.
- Exported patches applied by the repository's scripts reproduce the reviewed source
  tree exactly.

## Not covered

- No physical or cloud node has run this candidate, and the lite installer's default
  Podman mode has not been tried.
- No image with a declared signature has been installed. The installer now keeps the
  image verifier root-owned, as v2.1.34 requires, but no test checks that yet.
- Moving an existing node. `scripts/migrate-node.py` still targets 2.1.0-beta.2.
- Linked-signer signing has unit tests only.

What is left to do is in the [goals](../../archy-2.1.34-goals.md).
