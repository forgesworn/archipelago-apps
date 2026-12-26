import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('stage_runtime', ROOT / 'scripts/stage-runtime-payload.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class RuntimePayloadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.source, self.dest = root / 'source', root / 'frontend'
        (self.source / 'scripts').mkdir(parents=True)
        upstream = Path(os.environ['ARCHY_SOURCE']) / 'scripts'
        shutil.copyfile(upstream / 'release_payload.py', self.source / 'scripts/release_payload.py')
        (self.source / 'scripts/helper.py').write_text('patched-helper\n')
        (self.source / 'image-recipe/configs').mkdir(parents=True)
        (self.source / 'image-recipe/configs/service.conf').write_text('patched-config\n')
        (self.dest / 'archipelago-runtime/scripts').mkdir(parents=True)
        (self.dest / 'archipelago-runtime/scripts/obsolete.py').write_text('obsolete')
        (self.dest / 'index.html').write_text('dashboard')
        (self.dest / 'archipelago-runtime/radio.bin').write_bytes(b'upstream-binary')
        self.add_signed_release_inputs(upstream)

    def add_signed_release_inputs(self, upstream):
        """The verifier and Debian packages reach us only in the signed asset."""
        def sha(raw):
            return hashlib.sha256(raw).hexdigest()
        self.verifier = self.dest / module.VERIFIER
        self.verifier.write_bytes(b'native-verifier')
        pins = (upstream / 'image_verifier_inputs.py').read_text()
        real = '4fed14e55f861dc2ca99a76f43609da58f3f8f1b8159166f751e9d2f6680287a'
        self.assertIn(real, pins)
        (self.source / 'scripts/image_verifier_inputs.py').write_text(pins.replace(real, sha(b'native-verifier')))
        plan = json.dumps({
            'version': 3, 'architecture': 'amd64',
            # Older than upstream's one-day release gate, as any rebuild will be.
            'archive_policy': {'version': 1, 'mode': 'release-authenticated-debian-snapshot',
                               'qualified_at': '2026-01-01T00:00:00Z'},
            'repositories': [{'pocket': 'trixie', 'inrelease_sha256': sha(b'release'), 'indexes': []}],
            'packages': [{'architecture': 'amd64', 'pocket': 'trixie', 'filename': 'pool/a.deb',
                          'sha256': sha(b'package'), 'size': len(b'package')}],
        }).encode()
        source_plan = self.source / 'release-inputs/runtime-prerequisites/amd64.json'
        source_plan.parent.mkdir(parents=True)
        source_plan.write_bytes(plan)
        self.prerequisites = self.dest / module.PREREQUISITES
        self.package = self.prerequisites / 'mirror/trixie/pool/a.deb'
        for path, raw in ((self.prerequisites / 'plan.json', plan), (self.package, b'package'),
                          (self.prerequisites / 'mirror/trixie/dists/trixie/InRelease', b'release')):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)

    def stage(self):
        module.stage(self.source, self.dest, '2.1.34', 'a' * 40, 'b' * 64)

    def test_stages_patched_helpers_and_exact_declaration_preserving_binaries(self):
        self.stage()
        runtime = self.dest / 'archipelago-runtime'
        self.assertFalse((runtime / 'scripts/obsolete.py').exists())
        self.assertEqual((runtime / 'scripts/helper.py').read_text(), 'patched-helper\n')
        self.assertEqual((runtime / 'radio.bin').read_bytes(), b'upstream-binary')
        self.assertEqual(self.verifier.read_bytes(), b'native-verifier')
        self.assertEqual(self.package.read_bytes(), b'package')
        first = (runtime / 'RELEASE-PAYLOAD.json').read_bytes()
        self.stage()
        self.assertEqual(first, (runtime / 'RELEASE-PAYLOAD.json').read_bytes())
        (self.source / 'scripts/helper.py').write_text('new-helper\n')
        self.stage()
        self.assertNotEqual(first, (runtime / 'RELEASE-PAYLOAD.json').read_bytes())
        provenance = json.loads((runtime / 'FORGESWORN-BUNDLE.json').read_text())
        self.assertEqual(provenance['patches_sha256'], 'b' * 64)

    def assert_rejected_untouched(self, message):
        with self.assertRaisesRegex(ValueError, message):
            self.stage()
        self.assertTrue((self.dest / 'archipelago-runtime/scripts/obsolete.py').exists())

    def test_changed_verifier_is_rejected(self):
        self.verifier.write_bytes(b'other-verifier!')
        self.assert_rejected_untouched('image verifier identity mismatch')

    def test_missing_verifier_is_rejected(self):
        self.verifier.unlink()
        self.assert_rejected_untouched('not a regular source file')

    def test_changed_prerequisite_is_rejected(self):
        self.package.write_bytes(b'altered')
        self.assert_rejected_untouched('prerequisite identity mismatch')

    def test_missing_or_undeclared_prerequisites_are_rejected(self):
        extra = self.prerequisites / 'mirror/extra.deb'
        extra.write_bytes(b'extra')
        self.assert_rejected_untouched('differ from the source plan')
        extra.unlink()
        self.package.unlink()
        self.assert_rejected_untouched('differ from the source plan')

    def test_symlink_source_is_rejected_before_replacing_payload(self):
        (self.source / 'scripts/escape').symlink_to(self.dest / 'index.html')
        with self.assertRaises(ValueError):
            self.stage()
        self.assertTrue((self.dest / 'archipelago-runtime/scripts/obsolete.py').exists())

    def test_symlink_destination_cannot_replace_external_directory(self):
        runtime = self.dest / 'archipelago-runtime'
        shutil.rmtree(runtime / 'scripts')
        (runtime / 'scripts').symlink_to(self.source / 'scripts', target_is_directory=True)
        with self.assertRaises(ValueError):
            self.stage()
        self.assertEqual((self.source / 'scripts/helper.py').read_text(), 'patched-helper\n')


if __name__ == '__main__':
    unittest.main()
