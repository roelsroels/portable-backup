"""Run the cleanup path on disposable exports. No live mounts or credentials."""
from pathlib import Path
import tempfile
import unittest

from test_installed import DISPATCH, FUNCTIONS, ROOT, STUBS, shell


# The test user owns the private fixture. Translate its ID to root, use a
# synthetic mount table and limit all removal to these two fixture paths.
FIXTURE = r'''
umask 077
STAGING_ROOT="$1"
scenario="$2"
shift 2
fixture="$STAGING_ROOT/server-b"
export_dir="$fixture/export"
mkdir -p "$fixture"
: > "$STAGING_ROOT/mountinfo"
unset LOCAL_CLEAN_AFTER_CHECK
case "$scenario" in
    absent) ;;
    disabled) LOCAL_CLEAN_AFTER_CHECK=no ;;
    *) LOCAL_CLEAN_AFTER_CHECK=yes ;;
esac
prepare() {
    mkdir -p "$export_dir/metadata"
    for marker in HOSTNAME PREPARED_AT FRAMEWORK_VERSION SHA256SUMS; do
        echo fixture > "$export_dir/$marker"
    done
    ln -s "$STAGING_ROOT/outside" "$export_dir/link"
    case "$scenario" in
        symlink) mv "$export_dir" "$fixture/other"; ln -s "$fixture/other" "$export_dir" ;;
        permissions) chmod 0755 "$export_dir" ;;
        unexpected) echo "$STAGING_ROOT/outside"; return ;;
    esac
    echo "$export_dir"
}
stat() {
    python3 - "$2" "$4" <<'PY'
import os, sys
s = os.stat(sys.argv[2])
if sys.argv[1] == '%u:%a':
    print(f'{0 if s.st_uid == os.getuid() else 1}:{s.st_mode & 0o7777:o}')
else:
    assert sys.argv[1] == '%d:%i'
    print(f'{s.st_dev}:{s.st_ino}')
PY
}
realpath() { python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$3"; }
rm() {
    local target="${!#}"
    case "$target" in
        "$fixture/source") ;;
        "$export_dir")
            [[ "$*" == "-rf --one-file-system --preserve-root=all -- $export_dir" ]] || exit 98
            echo cleanup >> "$STAGING_ROOT/events"
            ;;
        *) exit 99 ;;
    esac
    command rm -rf -- "$target"
}
rsync() { cp -a "$export_dir/." "$fixture/source/"; }
sha256sum() { [[ "$scenario" != checksum ]]; }
restic() {
    echo "$1" >> "$STAGING_ROOT/events"
    if [[ "$scenario" == "$1" ]]; then return 23; fi
    if [[ "$1" == check ]]; then
        case "$scenario" in
            interrupt) kill -TERM "$$" ;;
            mismatch) echo different > "$export_dir/SHA256SUMS" ;;
            replaced) mv "$export_dir" "$fixture/old"; cp -a "$fixture/old" "$export_dir" ;;
            mount) echo "1 2 3:4 / $export_dir/metadata rw - ext4 /dev/example rw" > "$STAGING_ROOT/mountinfo" ;;
        esac
    fi
}
'''


class CleanupTests(unittest.TestCase):
    def run_case(self, scenario):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        (base / 'outside').write_text('keep')
        (base / 'events').touch()
        helpers = FUNCTIONS.replace('/proc/self/mountinfo', '"$STAGING_ROOT/mountinfo"')
        run = DISPATCH.replace('/opt/portable-backup/bin/rb-prepare-local', 'prepare')
        result = shell(STUBS + helpers + FIXTURE + run, str(base), scenario, 'run', 'server-b')
        self.assertEqual((base / 'outside').read_text(), 'keep')
        return result, base / 'server-b', (base / 'events').read_text().splitlines()

    def test_cleanup_follows_all_checks(self):
        result, host, events = self.run_case('success')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(events, ['backup', 'forget', 'check', 'cleanup'])
        self.assertFalse((host / 'export').exists())
        self.assertFalse((host / 'source').exists())

    def test_existing_settings_preserve_prepared_export(self):
        for case in ('disabled', 'absent'):
            with self.subTest(case=case):
                result, host, events = self.run_case(case)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((host / 'export').is_dir())
                self.assertFalse((host / 'source').exists())
                self.assertNotIn('cleanup', events)

    def test_failures_leave_private_export(self):
        for case in ('checksum', 'backup', 'forget', 'check', 'interrupt',
                     'unexpected', 'symlink', 'permissions', 'mismatch', 'replaced', 'mount'):
            with self.subTest(case=case):
                result, host, events = self.run_case(case)
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue((host / 'export').exists(), result.stderr)
                self.assertNotIn('cleanup', events)
                if case in ('backup', 'forget', 'check'):
                    self.assertEqual(result.returncode, 23)
                    self.assertEqual(events[-1], case)
                elif case in ('replaced', 'mount', 'mismatch', 'interrupt'):
                    self.assertEqual(events, ['backup', 'forget', 'check'])
                else:
                    self.assertEqual(events, [])

    def test_host_option_is_local_and_validated(self):
        lib = (ROOT / 'lib/common.sh').read_text()
        loader = lib[lib.index('rb_load_host()'):lib.index('rb_lock()')]
        loader = loader.replace('/etc/portable-backup/hosts', '$HOSTS')
        with tempfile.TemporaryDirectory() as tmp:
            hosts = Path(tmp)
            for name in ('server-a', 'server-b'):
                original = ROOT / 'config/hosts' / (name + '.conf')
                (hosts / original.name).write_text(original.read_text())
            test = STUBS + loader + '''
HOSTS="$1"
rb_load_host server-b
[[ "$LOCAL_CLEAN_AFTER_CHECK" == yes ]]
rb_load_host server-a
[[ -z "${LOCAL_CLEAN_AFTER_CHECK:-}" ]]
'''
            result = shell(test, tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            with (hosts / 'server-b.conf').open('a') as config:
                config.write('\nLOCAL_CLEAN_AFTER_CHECK=invalid\n')
            result = shell(test, tmp)
            self.assertIn('must be yes or no', result.stderr)
