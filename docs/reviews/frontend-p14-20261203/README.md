# Frontend p14 review: Spry relay pairing, Wildbloom Node stored files and storage sales after the 0.3.16 update

**Owner decision, 15 December: maintainer review (ZAT) is required for changes
to core Archipelago screens only. This release changes none, so it ships
without ZAT.** Since frontend p13 the Archy pins, the frontend build recipe and
every `neode-ui` patch are unchanged; the two new upstream patches (0046, 0047)
touch only the backend's Wildbloom Node compatibility list. The changes below
are in ForgeSworn's own packaged apps. The steps remain the acceptance
checklist for these screens.

**Revised 15 December.** At the owner's request this candidate now also carries
Wildbloom Node 0.3.16 and backend p14. It replaces the 3 December candidate
(`d50433f`), and any copy of the earlier pack is superseded.
Merging [PR74](https://github.com/forgesworn/archipelago-apps/pull/74)
publishes three things: the image
`ghcr.io/forgesworn/wildbloom-node:0.3.16-5e2a33a-1`,
`backend-v2.1.0-beta.2-p14` and `frontend-v2.1.0-beta.2-p14`.

## Candidate

- Branch `chore/frontend-p14`. The code under review is
  `b7b672a5274e50243b9015fbcb435800ed3fefd3`. The two later commits change CI
  only: `d25cab1` saves the tested image for this review and `0130f20` lets the
  packaged-services fixture build with Rust 1.94. Neither changes an image,
  backend or frontend input.
- Frontend: artifact `frontend-review-b7b672a5274e50243b9015fbcb435800ed3fefd3` from
  [frontend run 49507008442](https://github.com/forgesworn/archipelago-apps/actions/runs/49507008442).
  `frontend.tar.gz` SHA-256
  `4967046131fbd1a5c42d8d1101dce51a83fa42574681a17391e9b1d21853ee12`, input receipt
  `3f54e602fb1d887fec9af35d41bff4ea9a51232ba0bcd054e3da631741b67bc7`. Its packaged
  manifests name `ghcr.io/forgesworn/spry:0.1.0-a84bede-8` and
  `ghcr.io/forgesworn/wildbloom-node:0.3.16-5e2a33a-1`.
- Backend: artifact `node-review-b7b672a5274e50243b9015fbcb435800ed3fefd3` (x86-64) from
  [backend run 49507008449](https://github.com/forgesworn/archipelago-apps/actions/runs/49507008449),
  `archipelago` SHA-256
  `0faf828c615254af724b26fdc65f2e668128f44af5559c370ce4d8276cc84567`; artifact
  `node-review-arm64-b7b672a5274e50243b9015fbcb435800ed3fefd3` from
  [backend-arm64 run 49507008378](https://github.com/forgesworn/archipelago-apps/actions/runs/49507008378),
  `archipelago-arm64` SHA-256
  `61d469d0c9135d591001e3fe5b0b7ef9e9bd0d37175b23f405ac5f890831f39d`. Both are Archy
  `5aac0d2` with upstream patches 0001 to 0047 (source commit `0e7f468`); input receipt
  `e82bdaed7a193b9932597fe52691191e0acbac1a85b337d592b2dde603acc99f`.
- Wildbloom Node image: artifacts
  `wildbloom-node-review-d25cab156676d9b4816f6a297f6fc36f87803368-amd64` and `-arm64` from
  [images run 49508512617](https://github.com/forgesworn/archipelago-apps/actions/runs/49508512617),
  each the image that run built and smoke-tested, saved under its final tag.
  `wildbloom-node-amd64.tar.gz` SHA-256
  `a0a6d90715fe04aaa6dbdcda17ff203d28bf153f748c9e04976fa1d8f57ae284`,
  `wildbloom-node-arm64.tar.gz` SHA-256
  `b63ff4def4aad24770b2b83f30140d97624d6d17abe0219016dedf6e8ca4a14e`.
- Base: [frontend p13](https://github.com/forgesworn/archipelago-apps/releases/tag/frontend-v2.1.0-beta.2-p13),
  built from PR66 (`441ab40`), and backend p13. The Spry owner administration
  pack for p13 is [spry-owner-admin-20261115](../spry-owner-admin-20261115/README.md).

All artifacts are kept until 29 December.

## What changes for users

No Archipelago dashboard source, navigation, styles or UI assets change. The
dashboard bundle changes because it packages different app versions, and the
backend accepts the new Wildbloom Node package:

| Change | Source | User-visible effect |
| --- | --- | --- |
| Spry `77fbf90` → `a84bede` (`0.1.0-a84bede-8`) | PR68, PR69; spry-turn `72d5476`, `a84bede` | When the owner approves **Pair with KithMoot**, Spry now uses the relays the node currently has selected. Before, a previously saved set could be reused after the selection changed. New refusals: **Invalid relay settings.**, **Your node needs a selected Nostr relay before pairing.** and **Relay settings are unavailable.** Relay connection outcomes are logged. No Spry HTML, CSS or JavaScript changes. |
| Wildbloom Node 0.3.5 → 0.3.15 with Shelter Kit 0.6.1 | PR70; wildbloom-node #106 | Stored HTML, SVG and XML files open as downloads instead of rendering in the browser. Images, audio and video still display inline. All successful file responses carry `nosniff`. |
| Wildbloom Node 0.3.15 → 0.3.16 with Shelter Kit 0.6.3 | PR74; wildbloom-node #109, #112 to #115, #119, #120; shelter-kit #49, #50, #52 | No screen change. The node refuses to fetch a mirrored file from an origin that resolves to the special-purpose IPv6 ranges 2001::/23 (Teredo and others), 6to4 2002::/16 and 3fff::/20. Android packages stored in group mode are described as `.apk`. Dependency advisories cleared (url 2.5.9; heapless 0.9.4 through a vendored faster-hex). |
| Backend compatibility | upstream patches 0046 and 0047; backend p14 | The backend accepts the exact Wildbloom Node images `0.3.15-165798d-1` and `0.3.16-5e2a33a-1` for existing sales; adjacent unreviewed tags are still refused. Not a screen change. |

A node on p13 runs Wildbloom Node 0.3.5 and moves straight to 0.3.16. Existing
storage sales and payment recovery remain accepted. The Wildbloom Node desktop
UI files that changed between these versions (`desktop/ui/*`, the Drop window,
the desktop update check) belong to the desktop app, not the node container
Archipelago installs.

## Review setup

Use a disposable or private review node already on 2.1.0-beta.2 with Spry and
Wildbloom Node installed, with storage selling set up under
**Settings → Storage & selling**, so the upgrade path is exercised. Keep the
node's backup until the review ends.

Follow the [existing-node beta2 upgrade recipe](../../existing-node-beta2-upgrade.md)
with `PATCH_LEVEL=14`, `ARCHY_APPS_REF=b7b672a5274e50243b9015fbcb435800ed3fefd3` and these
candidate files in place of the release downloads (p14 is not published until
the merge):

```sh
# x86-64 node:
gh run download 49507008449 -R forgesworn/archipelago-apps -n node-review-b7b672a5274e50243b9015fbcb435800ed3fefd3 -D candidate
cp candidate/backend-review/archipelago candidate/backend-review/archipelago.sha256 .
cp candidate/backend-review/inputs.sha256 backend-inputs.sha256
# arm64 node instead:
gh run download 49507008378 -R forgesworn/archipelago-apps -n node-review-arm64-b7b672a5274e50243b9015fbcb435800ed3fefd3 -D candidate
cp candidate/archipelago-arm64 candidate/archipelago-arm64.sha256 .
cp candidate/inputs.sha256 backend-inputs.sha256
# Both:
gh run download 49507008442 -R forgesworn/archipelago-apps -n frontend-review-b7b672a5274e50243b9015fbcb435800ed3fefd3
mv inputs.sha256 frontend-inputs.sha256
sha256sum -c "${BACKEND_ASSET}.sha256" frontend.sha256
```

Before updating Wildbloom Node, load the candidate image into the node's
rootless Podman store. The node never re-pulls a tag it already has, so the
update uses this image. Use `arm64` in place of `amd64` on an arm64 node:

```sh
gh run download 49508512617 -R forgesworn/archipelago-apps -n wildbloom-node-review-d25cab156676d9b4816f6a297f6fc36f87803368-amd64
sha256sum -c wildbloom-node-amd64.sha256
ssh "$NODE" 'cd / && runuser -u archipelago -- env HOME=/home/archipelago \
  XDG_RUNTIME_DIR=/run/user/1000 podman load' < wildbloom-node-amd64.tar.gz
```

The archive goes over standard input, so the recipe's `umask 077` cannot leave
a root-only copy on the node that the `archipelago` user cannot read.

It should print `Loaded image: ghcr.io/forgesworn/wildbloom-node:0.3.16-5e2a33a-1`.
The review node keeps this branch build under the final tag afterwards; the
image published on merge is rebuilt from the same inputs.

Have ready: a KithMoot app signed in on a phone or desktop; one small `.html`,
one `.svg` and one `.png` file to store through Wildbloom.

## Named screens and steps

| Screen | Steps | Expected result |
| --- | --- | --- |
| My Apps → Spry → Pair with KithMoot | Open Spry from **My Apps**. Choose **Pair with KithMoot** and approve the node request in the KithMoot app. | Pairing completes as on p13; **Open KithMoot app** and **Copy pairing link** still appear. |
| Same, after changing relays | Change the node's selected Nostr relay, then pair a second device and approve. | The new pairing uses the newly selected relay; the second device connects without re-pairing the first. |
| Same, with no relay selected | Clear the node's selected relays (test node only) and start pairing. | Approval is refused with **Your node needs a selected Nostr relay before pairing.**; the screen stays usable and pairing succeeds once a relay is selected again. |
| Spry relay at a glance, call access | Repeat steps 1 to 5 of the [p13 pack](../spry-owner-admin-20261115/README.md). | Unchanged from p13. |
| Wildbloom Node update | Update Wildbloom Node from the review catalogue. | The app runs `ghcr.io/forgesworn/wildbloom-node:0.3.16-5e2a33a-1`, starts and reports healthy. Stored files and existing sales remain. |
| Settings → Storage & selling | After the update, open the screen. Check the saved offer and usage, then go through **Review and apply** without changing the offer. | The offer and usage show as before the update. Applying is offered and completes; it is not blocked as an incompatible node package. |
| Wildbloom stored files | Open the stored `.png`, then the `.html` and `.svg`. | The image displays in the browser. The HTML and SVG download as files and do not render or run in the page. |

Check the Spry steps at 390px and 1440px in both standalone and embedded views
(no second navigation or wallpaper inside the dashboard).

## Verification completed

- This candidate on the branch (publishing skipped, as the branch is not main):
  - Images run 49508512617: Wildbloom Node built on both architectures,
    which runs the Node and Shelter suites with the package patches; smoke
    tests; volume upgrades from `0.2.2-b3b254b-2` and `0.3.5-4474ce1-2` (x86-64)
    and from the current `0.3.15-165798d-1` (both architectures) without
    changing stored bytes; seller capacity. The loaded arm64 image reports
    `wildbloomd 0.3.16`.
  - Packaged storage services run 49509021361 (`0130f20`): purchase, upload,
    restart, audit and renewal through the packaged browser.
  - Frontend run 49507008442: build, dashboard UI tests, retaining the review
    candidate and storage settings browser acceptance.
  - Backend runs 49507008449 and 49507008378: all patches applied to a full
    Archy checkout, Archipelago tests (3,124 passed, including the Wildbloom
    storage compatibility tests), container, ingress, host-operation and patch
    tests, the dashboard profile on a packaged node running the candidate
    image, both release builds and a fresh Debian host with the existing
    Docker runtime.
  - Validate: Python repository tests, sales and discovery configuration
    tests, and patch application.
- Locally: all 47 patches apply in order to a clean Archy `5aac0d2`. Both
  package patches apply to Wildbloom Node `5e2a33a` and Shelter Kit `d16ce31`,
  and the regenerated lockfile passes `cargo metadata --locked`.
- Earlier, for the 3 December candidate: Spry `cargo test --locked --workspace`
  and a Linux release build of `spry-node` (PR68, PR69); both container
  architectures through the Node and Shelter suites, MIME and range checks,
  old-volume upgrades and storage proofs for 0.3.15
  ([run 44081003427](https://github.com/forgesworn/archipelago-apps/actions/runs/44081003427)).

The same images run reports a failure in the separate Wildbloom web app
(`wildbloom`, unchanged at `ee21ed5`): changing the workflow file made CI
rebuild that already-published image for its smoke test, and its build-time
`npm audit` now fails on new advisories in its pinned dependencies
(cross-spawn, miniflare, wrangler, ws). It is not part of this candidate and is
not republished.

## Not covered

- No installed-node run of this candidate.
- p13 ships Wildbloom Node `0.3.5-b9a7cf4-3`. CI upgrades from
  `0.2.2-b3b254b-2`, `0.3.5-4474ce1-2` and `0.3.15-165798d-1`, not from that
  exact build; the **Wildbloom Node update** step on a p13 review node covers it.
- The image archives were checked with `docker load` on an arm64 machine (exact
  tag, `wildbloomd 0.3.16`), not with `podman load` on a node.
- No captures: the dashboard UI itself is unchanged, and Spry's UI files are
  unchanged since the p13 captures.
- Physical-client acceptance.
