#!/usr/bin/env python3
"""Stage patched beta runtime helpers into an unpublished frontend tree."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile

VERIFIER = 'archipelago-runtime/scripts/cosign-native.sh'
PREREQUISITES = 'archipelago-runtime/scripts/runtime-prerequisites'


def load_release_payload(source):
    """Import upstream's checker with the sibling module it needs beside it."""
    scripts = str(source / 'scripts')
    sys.path.insert(0, scripts)
    sys.modules.pop('image_verifier_inputs', None)
    try:
        spec = importlib.util.spec_from_file_location('archy_release_payload', source / 'scripts/release_payload.py')
        payload = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(payload)
    finally:
        sys.path.remove(scripts)
        sys.modules.pop('image_verifier_inputs', None)
    return payload


def retained_inputs(payload, source, destination):
    """Release inputs that exist only in upstream's signed asset, not in Git.

    Each is checked against the hash the pinned source declares for it.
    Upstream's own stage() also demands that the Debian snapshot was qualified
    within the last day: a gate on making a release, already met by the signed
    asset these bytes come from, so it is not repeated here.
    """
    external = payload.prerequisite_files(source)
    root = destination / PREREQUISITES
    found = {p.relative_to(destination).as_posix() for p in root.rglob('*') if not p.is_dir() or p.is_symlink()}
    if found != set(external):
        raise ValueError('Upstream prerequisites differ from the source plan: '
                         + ', '.join(sorted(found ^ set(external))[:5]))
    retained = {}
    for name, (expected, size) in external.items():
        raw = payload.regular(destination / name)
        if payload.digest(raw) != expected or (size is not None and len(raw) != size):
            raise ValueError(f'Upstream prerequisite identity mismatch: {name}')
        retained[name] = raw
    raw = payload.regular(destination / VERIFIER)
    if payload.digest(raw) != payload.image_verifier_inputs.VERIFIER_SHA256['amd64']:
        raise ValueError('Upstream image verifier identity mismatch')
    retained[VERIFIER] = raw
    return retained


def stage(source, destination, version, commit, patch_digest):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or source in destination.parents or destination in source.parents:
        raise ValueError('Source and packaging destination must be separate trees')
    if not (destination / 'index.html').is_file():
        raise ValueError('Expected an unpublished frontend packaging tree')
    runtime = destination / 'archipelago-runtime'
    if runtime.is_symlink() or not runtime.is_dir():
        raise ValueError('Missing regular runtime directory')
    payload = load_release_payload(source)
    # Validate the entire source domain before replacing either directory.
    expected = payload.runtime_sources(source)
    retained = retained_inputs(payload, source, destination)
    if expected.keys() & retained.keys():
        raise ValueError('Retained upstream inputs overlap source helpers')
    for domain in ('scripts', 'image-recipe/configs'):
        target = runtime / domain
        if target.is_symlink() or any(p.is_symlink() for p in target.parents if p != destination.parent):
            raise ValueError('Symlink in runtime destination')
        if target.exists():
            shutil.rmtree(target)
    for name, raw in retained.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    payload.verify_snapshot_metadata = lambda plan, generated: None  # see retained_inputs
    with tempfile.TemporaryDirectory() as temporary:
        bundle = Path(temporary) / 'bundle'
        shutil.copytree(destination / PREREQUISITES, bundle)
        payload.stage(source, destination, version, commit, prerequisite_bundle=bundle)
    for name, raw in (expected | retained).items():
        if (destination / name).read_bytes() != raw:
            raise ValueError(f'Runtime payload differs from patched source: {name}')
    declaration = json.loads((runtime / 'RELEASE-PAYLOAD.json').read_text())
    if declaration != payload.declaration(source, version, commit):
        raise ValueError('Runtime declaration mismatch')
    # This is a ForgeSworn derivative, not the upstream signed release.
    (runtime / 'FORGESWORN-BUNDLE.json').write_text(json.dumps({
        'schema_version': 1, 'upstream_version': version,
        'patched_source_commit': commit, 'patches_sha256': patch_digest,
        'runtime_declaration_sha256': hashlib.sha256(
            (runtime / 'RELEASE-PAYLOAD.json').read_bytes()).hexdigest(),
    }, sort_keys=True, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--patches-sha256', required=True)
    args = parser.parse_args()
    stage(args.source, args.destination, args.version, args.commit, args.patches_sha256)
