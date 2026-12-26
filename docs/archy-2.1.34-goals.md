# Archipelago v2.1.34 goals and handover

Updated 26 December 2026. The [review pack](reviews/archy-2.1.34-20261226/README.md)
holds the exact candidate, digests, test results and limits. The
[upstream notes](upstream-notes.md#rebase-onto-v2134-archy-f40a28e) record what
changed in the patches.

**Outcome:** our integration runs on Archipelago v2.1.34, first on fresh nodes and
then on the existing node, with no loss of apps, identities, wallet state or files.

**Now:** branch `feat/archy-2.1.34` is rebased, built and pushed. It is not merged,
nothing is published from it, and no installed node has run it.

## Goals, in order

### 1. Maintainer review (ZAT)

Maintainer must review and approve UI work on Settings → Storage & selling
(including sales and refunds), My Apps, and the app identity picker and signing
prompt before merging or approval. ZAT pending.

- [ ] The owner passes the review pack to the maintainer. Nobody else contacts them.
- [ ] Record the decision and the reviewed revision in the pack.

The CI artifacts expire on 9 January 2027. If the review runs past that, run the
workflows again and refresh the digests.

**Done when:** the pack records explicit approval of the exact candidate.

### 2. Merge and publish

Needs goal 1.

- [ ] Check for a newer upstream release. Its changelog still listed 2.1.34 as "in
  qualification" on 26 December. A new pin needs a new candidate and review.
- [ ] Merge. `main` then publishes the backend, the dashboard and the Wildbloom and
  Spry images. Check each published digest.

**Done when:** all workflows pass on `main` and every image tag in the manifests
can be pulled.

### 3. Accept a fresh install

Use a disposable host, not an existing node.

- [ ] Run `node/install-lite.sh`. Confirm that `/opt/archipelago/scripts` and every
  directory above it belong to root and that an image with a signature installs.
- [ ] Install Wildbloom, Wildbloom Node and Spry, then follow the review pack's steps.
- [ ] Sign through a linked signer. Only unit tests cover that on v2.1.34.

**Done when:** the pack's steps pass on an installed node.

### 4. Move the existing node

Separate work, needing its own backup and the owner's go-ahead.

- [ ] Update `scripts/migrate-node.py`, `tests/migration/` and the migration
  workflow. All three are fixed to the move from alpha to 2.1.0-beta.2. The
  migration test also extracts the first-boot script from its old place.
- [ ] Keep the dashboard's runtime `scripts` directory owned by root. The migration
  fixture currently hands the whole dashboard directory to the service user, and the
  daemon would then refuse the image verifier.
- [ ] Rehearse on a restored copy before touching the live node. The
  [beta 2 handover](archy-beta2-goals.md) describes the method.

**Done when:** the live node runs v2.1.34 with its apps and data checked.

## Smaller follow-ups

- [ ] Build a second dashboard bundle from upstream's signed arm64 release, then
  publish the arm64 backend again. It is held at this version because our only
  bundle carries the x86-64 image verifier. No arm64 node can move to v2.1.34
  until this is done.
- [ ] After **Cancel** in the identity picker, the signing prompt offers "Node default
  identity", though approving it always fails. Ask for an identity first instead. This
  is a core screen, so it needs maintainer review.
- [ ] Move Wildbloom past `cf5b86b`. Newer commits drop the wording "Read the story
  instead", which `tests/smoke/wildbloom.sh` looks for.
- [ ] Restore the two port guard tests that `backend.yml` leaves out once upstream
  updates its reviewed port lists.
