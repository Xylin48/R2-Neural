"""Synthetic regression tests for the portable mirror format."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import acquire
import mirror


class MirrorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.name = 'fixture'
        self.files = {'weights.bin': bytes(range(256)) * 9 + b'last',
                      'config.json': b'{"fixture":true}', 'vocab.json': b'{}'}
        self.spec = {'repo': 'fixture/model', 'revision': 'a' * 40,
                     'weights': 'weights.bin', 'files': list(self.files),
                     'sha256': hashlib.sha256(self.files['weights.bin']).hexdigest()}
        self.source = acquire.candidate_dir(self.root, self.name, self.spec)
        self.source.mkdir(parents=True)
        for filename, data in self.files.items():
            (self.source / filename).write_bytes(data)
        self.receipt = {'repo': self.spec['repo'], 'revision': self.spec['revision'],
                        'files': acquire.check_files(self.source, self.spec)}
        (self.source / 'receipt.json').write_text(json.dumps(self.receipt))
        self.destination = mirror.mirror_dir(self.root, self.name, self.spec)

    def pack(self):
        return mirror.pack(self.root, self.name, self.spec, chunk_bytes=256)

    def inspect(self):
        return mirror.inspect_snapshot(self.destination, self.name, self.spec)

    def restore(self):
        return mirror.restore(self.root, self.name, self.spec)

    def test_roundtrip_and_repeat(self):
        manifest = self.pack()
        self.assertEqual(len(manifest['files'][0]['parts']), 10)
        self.assertEqual(manifest['files'][0]['parts'][-1]['bytes'], 4)
        self.assertEqual(self.inspect(), manifest)
        shutil.rmtree(self.source)
        self.assertEqual(self.restore(), self.receipt)
        for filename, data in self.files.items():
            self.assertEqual((self.source / filename).read_bytes(), data)
        self.assertEqual(self.restore(), self.receipt)

    def test_corruption_and_failed_restore(self):
        self.pack()
        part = self.destination / 'f000-p000001.part'
        part.write_bytes(b'x' * 256)
        shutil.rmtree(self.source)
        with self.assertRaisesRegex(ValueError, 'part checksum'):
            self.restore()
        self.assertFalse(self.source.exists())

    def test_missing_and_extra(self):
        self.pack()
        extra = self.destination / 'extra.part'
        extra.write_bytes(b'x')
        with self.assertRaisesRegex(ValueError, 'unexpected files'):
            self.inspect()
        extra.unlink()
        (self.destination / 'f000-p000000.part').unlink()
        with self.assertRaises(FileNotFoundError):
            self.inspect()

    def test_reordered_manifest(self):
        m = self.pack()
        m['files'][0]['parts'].reverse()
        (self.destination / 'manifest.json').write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError, 'part sequence'):
            self.inspect()

    def test_wrong_upstream_hash(self):
        self.pack()
        self.spec['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'pinned upstream'):
            self.inspect()

    def test_existing_cache_preserved(self):
        self.pack()
        (self.source / 'config.json').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'receipt mismatch'):
            self.restore()
        self.assertEqual((self.source / 'config.json').read_bytes(), b'changed')

    def test_default_chunk_size(self):
        data = b'\xff' * (mirror.CHUNK_BYTES + 17)
        (self.source / 'weights.bin').write_bytes(data)
        self.spec['sha256'] = hashlib.sha256(data).hexdigest()
        self.receipt['files'] = acquire.check_files(self.source, self.spec)
        (self.source / 'receipt.json').write_text(json.dumps(self.receipt))
        manifest = mirror.pack(self.root, self.name, self.spec)
        self.assertEqual([p['bytes'] for p in manifest['files'][0]['parts']],
                         [mirror.CHUNK_BYTES, 17])
        shutil.rmtree(self.source)
        self.restore()
        self.assertEqual((self.source / 'weights.bin').read_bytes(), data)

    def test_duplicate_pack(self):
        self.pack()
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.pack()
        self.inspect()


if __name__ == '__main__':
    unittest.main()
