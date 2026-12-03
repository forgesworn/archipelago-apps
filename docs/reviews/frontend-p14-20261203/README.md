# Frontend p14 review: Spry relay pairing and Wildbloom Node blob viewing

**Maintainer must review and approve UI work on the Spry pairing approval
(**My Apps → Spry → Pair with KithMoot**) and Wildbloom Node stored-file
viewing, as installed from Archipelago, before merging or approval. ZAT
pending.**

The owner asked on 3 December for this pack and for no bump or release until
the maintainer approves. [PR74](https://github.com/forgesworn/archipelago-apps/pull/74)
stays unmerged until approval is recorded on it; merging publishes
`frontend-v2.1.0-beta.2-p14`. No maintainer has been contacted.

## Candidate

- Branch `chore/frontend-p14` at `d50433f5d3f5dad3ae8e36df932d49dfc1948b32`;
  the only change is `FRONTEND_PATCH_LEVEL=14` in `PINS`.
- Review build: artifact `frontend-review-d50433f5d3f5dad3ae8e36df932d49dfc1948b32` from
  [frontend run 47115214049](https://github.com/forgesworn/archipelago-apps/actions/runs/47115214049),
  kept until 17 December. `frontend.tar.gz` SHA-256
  `3ff41e95e03ef9243bacc8a8f4b4d80a81858a65ca625bda93b7f7c08d850253`, input receipt
  `e47b4e052b608be39d4a1c6a3085d87d4e0baec05c6446bc32445e455b748a17`. Its packaged
  manifests name `ghcr.io/forgesworn/spry:0.1.0-a84bede-8` and
  `ghcr.io/forgesworn/wildbloom-node:0.3.15-165798d-1`.
- Base: [frontend p13](https://github.com/forgesworn/archipelago-apps/releases/tag/frontend-v2.1.0-beta.2-p13),
  built from PR66 (`441ab40`). Its own Spry owner administration pack is
  [spry-owner-admin-20261115](../spry-owner-admin-20261115/README.md).

## What changes for users

No Archipelago dashboard source, navigation, styles or UI assets change. The
dashboard bundle changes because it packages different app versions:

| Change | Source | User-visible effect |
| --- | --- | --- |
| Spry `77fbf90` → `a84bede` (`0.1.0-a84bede-8`) | PR68, PR69; spry-turn `72d5476`, `a84bede` | When the owner approves **Pair with KithMoot**, Spry now uses the relays the node currently has selected. Before, a previously saved set could be reused after the selection changed. New refusals: **Invalid relay settings.**, **Your node needs a selected Nostr relay before pairing.** and **Relay settings are unavailable.** Relay connection outcomes are logged. No Spry HTML, CSS or JavaScript changes. |
| Wildbloom Node 0.3.5 → 0.3.15 with Shelter Kit 0.6.1 | PR70; wildbloom-node #106 | Stored HTML, SVG and XML files open as downloads instead of rendering in the browser. Images, audio and video still display inline. All successful file responses carry `nosniff`. Existing storage sales and payment recovery remain accepted. |
| Backend compatibility | upstream patch 0046 | The backend accepts the exact new Wildbloom Node image (`0.3.15-165798d-1`) for existing sales; adjacent unreviewed tags are still refused. Not a screen change. |

The Wildbloom Node desktop UI files that changed between those versions
(`desktop/ui/*`, the Drop window) belong to the desktop app, not the node
container Archipelago installs.

## Review setup

Use a disposable or private review node already on 2.1.0-beta.2 with Spry and
Wildbloom Node installed, so the upgrade path is exercised. Follow the
[existing-node beta2 upgrade recipe](../../existing-node-beta2-upgrade.md) with
the published backend p13 (`backend-v2.1.0-beta.2-p13`, which already carries
patch 0046). Where the recipe downloads `frontend.tar.gz`, `frontend.sha256`
and `inputs.sha256` from the frontend release, use the same three files from
the review artifact instead:

```sh
gh run download 47115214049 -R forgesworn/archipelago-apps -n frontend-review-d50433f5d3f5dad3ae8e36df932d49dfc1948b32
mv inputs.sha256 frontend-inputs.sha256
sha256sum -c frontend.sha256
```

The artifact is kept for 14 days. Keep the node's backup until the review
ends.

Have ready: a KithMoot app signed in on a phone or desktop; one small `.html`,
one `.svg` and one `.png` file to store through Wildbloom.

## Named screens and steps

| Screen | Steps | Expected result |
| --- | --- | --- |
| My Apps → Spry → Pair with KithMoot | Open Spry from **My Apps**. Choose **Pair with KithMoot** and approve the node request in the KithMoot app. | Pairing completes as on p13; **Open KithMoot app** and **Copy pairing link** still appear. |
| Same, after changing relays | Change the node's selected Nostr relay, then pair a second device and approve. | The new pairing uses the newly selected relay; the second device connects without re-pairing the first. |
| Same, with no relay selected | Clear the node's selected relays (test node only) and start pairing. | Approval is refused with **Your node needs a selected Nostr relay before pairing.**; the screen stays usable and pairing succeeds once a relay is selected again. |
| Spry relay at a glance, call access | Repeat steps 1 to 5 of the [p13 pack](../spry-owner-admin-20261115/README.md). | Unchanged from p13. |
| Wildbloom Node update | Update Wildbloom Node from the review catalogue. | Stored files, existing sales and payment recovery remain; the app starts and reports healthy. |
| Wildbloom stored files | Open the stored `.png`, then the `.html` and `.svg`. | The image displays in the browser. The HTML and SVG download as files and do not render or run in the page. |

Check the Spry steps at 390px and 1440px in both standalone and embedded views
(no second navigation or wallpaper inside the dashboard).

## Verification completed

- Frontend workflow on the branch: build, dashboard UI tests, retaining the review
  candidate and storage settings browser acceptance passed; publishing was
  skipped because the branch is not main.
- PR68 and PR69: Spry `cargo test --locked --workspace` and a Linux release
  build of `spry-node`.
- PR70: 111 Python repository tests, sales and discovery configuration tests,
  patch application, both container architectures through the Node and
  Shelter suites, active/passive MIME and range checks, old-volume upgrades
  and storage proofs ([run 44081003427](https://github.com/forgesworn/archipelago-apps/actions/runs/44081003427)).

## Not covered

- No installed-node run of this candidate yet; that is the ZAT step.
- No captures: the dashboard UI itself is unchanged, and Spry's UI files are
  unchanged since the p13 captures.
- Physical-client acceptance.

Record the maintainer's decision and the reviewed revision on PR74.
