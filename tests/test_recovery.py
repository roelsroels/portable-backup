"""Synthetic recovery kit tests. Never read a real host configuration."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
KIT = runpy.run_path(str(ROOT / 'bin/backup-recovery'))


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.source = self.base / 'settings'
        self.source.write_text('other ignore\nbackup selected\n')
        self.source.chmod(0o600)
        self.target = self.base / 'recovered'
        self.cfg = {'files': [str(self.source)],
                    'line_filters': {str(self.source): '^backup '}}
        self.blob = KIT['package'](self.cfg)

    def test_select_lines_and_drop_ins(self):
        drop = self.base / 'service.d'
        drop.mkdir()
        (drop / 'override.conf').write_text('[Service]\n')
        (drop / 'override.conf').chmod(0o600)
        (drop / 'previous.bak').write_text('omit')
        self.cfg['drop_in_dirs'] = [str(drop)]
        self.cfg['files'].append(str(drop / 'override.conf'))
        blob = KIT['package'](self.cfg)
        KIT['unpack'](blob, self.target)
        manifest = json.loads((self.target / KIT['MANIFEST']).read_text())
        self.assertEqual(len(manifest), 2)
        recovered = self.target / str(self.source)[1:]
        self.assertEqual(recovered.read_text(), 'backup selected\n')
        self.assertEqual(recovered.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            KIT['unpack'](blob, self.target)

    def test_reject_missing_unsafe_or_unmatched_input(self):
        with self.assertRaises(ValueError):
            KIT['package']({**self.cfg, 'line_filters': {str(self.source): '^missing '}})
        self.source.chmod(0o666)
        with self.assertRaises(ValueError):
            KIT['package'](self.cfg)
        self.source.unlink()
        with self.assertRaises(FileNotFoundError):
            KIT['package'](self.cfg)
        self.source.symlink_to(self.base)
        with self.assertRaises(ValueError):
            KIT['package'](self.cfg)

    def test_refuse_traversal_links_duplicates_and_bad_checksum(self):
        for case in ('../escape', '/absolute', 'link', 'duplicate', 'mismatch'):
            with self.subTest(case=case):
                buf = io.BytesIO()
                with tarfile.open(fileobj=buf, mode='w:gz') as archive:
                    if case == 'link':
                        info = tarfile.TarInfo(case)
                        info.type = tarfile.SYMTYPE
                        info.linkname = '../escape'
                        archive.addfile(info)
                    else:
                        KIT['add_file'](archive, case, b'data')
                        if case == 'duplicate':
                            KIT['add_file'](archive, case, b'data')
                    manifest = {case: {'mode': 0o600, 'sha256': KIT['digest'](b'wrong')}}
                    KIT['add_file'](archive, KIT['MANIFEST'], json.dumps(manifest).encode())
                with self.assertRaises(ValueError):
                    KIT['unpack'](buf.getvalue(), self.target)
                self.assertFalse(self.target.exists())

    def test_storage_source_is_checked_before_encryption(self):
        self.target.mkdir()
        config = self.base / 'config'
        config.write_text(json.dumps({'mount': str(self.base), 'destination': str(self.target),
                                      'source': 'https://storage.example.invalid'}))
        config.chmod(0o600)
        with patch('os.geteuid', return_value=0), \
             patch.dict(KIT['create'].__globals__, trusted_file=lambda p: p.read_bytes()), \
             patch('subprocess.check_output', return_value='wrong-source\n'):
            with self.assertRaisesRegex(ValueError, 'storage source'):
                KIT['create'](config)
        self.assertEqual(list(self.target.iterdir()), [])

    def test_reject_wrong_digest_before_invoking_age(self):
        archive = self.base / 'kit.age'
        archive.write_bytes(b'changed')
        args = ['backup-recovery', 'unpack', str(archive), str(self.target),
                '--identity', 'unused', '--sha256', '0' * 64]
        with patch('sys.argv', args), patch('subprocess.run') as cmd, patch('os.umask'):
            with self.assertRaisesRegex(ValueError, 'trusted digest'):
                KIT['main']()
        cmd.assert_not_called()
        self.assertFalse(self.target.exists())

    @unittest.skipUnless(shutil.which('age') and shutil.which('age-keygen'), 'age unavailable')
    def test_real_hybrid_encryption_and_tamper_detection(self):
        key = self.base / 'identity'
        subprocess.run(['age-keygen', '-o', key], check=True, stderr=subprocess.PIPE)
        public = subprocess.check_output(['age-keygen', '-y', key], text=True).strip()
        if not public.startswith('age1pq1'):
            self.skipTest('age 1.4 or newer required')
        encrypted = KIT['age']('-e', '-r', public, data=self.blob)
        archive = self.base / 'kit.age'
        archive.write_bytes(encrypted)
        args = ['backup-recovery', 'unpack', str(archive), str(self.target),
                '--identity', str(key), '--sha256', hashlib.sha256(encrypted).hexdigest()]
        with patch('sys.argv', args), patch('os.umask'):
            KIT['main']()
        self.assertEqual((self.target / str(self.source)[1:]).read_text(), 'backup selected\n')
        corrupted = encrypted[:-1] + bytes([encrypted[-1] ^ 1])
        failure = subprocess.run(['age', '-d', '-i', key], input=corrupted, capture_output=True)
        self.assertNotEqual(failure.returncode, 0)
