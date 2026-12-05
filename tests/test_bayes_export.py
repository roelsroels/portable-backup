"""Exercise locked logical export behavior without reading a real Bayes database."""
import os
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CODE = (ROOT / 'source/source-backup-prepare.sh').read_text()
FUNCTION = CODE[CODE.index('export_spamassassin_bayes() {'):CODE.index('log "Preparing')]


class BayesExportTests(unittest.TestCase):
    def run_export(self, mode):
        temporary = tempfile.TemporaryDirectory(prefix='bayes export ')
        self.addCleanup(temporary.cleanup)
        root = pathlib.Path(temporary.name)
        (root / 'metadata').mkdir()
        script = r'''
set -euo pipefail
NEW="$1"
BAYES_USER=example-service
log() { :; }
fail() { echo "$*" >&2; exit 1; }
have() { return 0; }
id() { return 0; }
timeout() { shift; "$@"; }
sudo() {
  [[ "$PWD" == / ]] || return 90
  printf '%s\n' "$*" >> "$NEW/calls"
  case "${@: -1}" in
    --sync) [[ "$MODE" != sync-failure ]];;
    --backup)
      [[ "$MODE" != backup-failure ]] || return 7
      [[ "$MODE" == empty ]] || printf 'v 3 db_version\nt token 2 4\ns seen-message s\n'
      ;;
    magic)
      [[ "$MODE" != statistics-failure ]] || return 8
      printf 'synthetic Bayes statistics\n'
      ;;
  esac
}
'''
        result = subprocess.run(['bash', '-c', script + FUNCTION + '\nexport_spamassassin_bayes', 'fixture', str(root)],
                                env={**os.environ, 'MODE': mode}, capture_output=True, text=True)
        return result, root

    def test_sync_precedes_complete_export_and_statistics(self):
        result, root = self.run_export('success')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((root / 'exports/spamassassin/bayes-backup.txt').read_text(),
                         'v 3 db_version\nt token 2 4\ns seen-message s\n')
        self.assertFalse((root / 'exports/spamassassin/bayes-backup.txt.tmp').exists())
        calls = (root / 'calls').read_text().splitlines()
        self.assertEqual([line.split()[-1] for line in calls], ['--sync', '--backup', 'magic'])
        self.assertTrue(all('-u example-service -H sa-learn' in line for line in calls))

    def test_sync_failure_aborts_before_export(self):
        result, root = self.run_export('sync-failure')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('--backup', (root / 'calls').read_text())

    def test_failed_or_empty_export_is_not_published(self):
        for mode in ['backup-failure', 'empty']:
            with self.subTest(mode=mode):
                result, root = self.run_export(mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((root / 'exports/spamassassin/bayes-backup.txt').exists())
                self.assertNotIn('magic', (root / 'calls').read_text())

    def test_statistics_failure_aborts_preparation(self):
        result, _ = self.run_export('statistics-failure')
        self.assertNotEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
