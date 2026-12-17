# Validation

## Completed

- Read-only retrieval of active runtime/helper/config/unit files from both installed roles.
- The 20 files derived from the installations have sanitized hashes and change descriptions in `SOURCE-PARITY.json`.
- The isolated regression suite exercises Bash syntax, parity hashes, the command surface, snapshot and restore behavior, rsync status handling, cache defaults, email rendering, Bayes exports and the backup pipeline. The interactive menu test needs an attached terminal and runs in Linux CI.
- Staging tests run the backup dispatch against temporary fixtures. They check opt-in and upgrade behavior, host isolation, permission and path checks, directory replacement, nested mounts, checksum and marker failures, interruptions, and the ordering of snapshot creation, retention, integrity checking and cleanup.
- Original usage/report/email functions generated the synthetic examples; four PNG previews were rendered in Chromium and visually inspected.
- The curated package passed the source-identity scan and archive/manifest checks.

Recovery kit tests exercise filters, drop-ins, unsafe or missing inputs, storage source validation, checksum mismatch, path traversal and existing destinations. The synthetic age round trip and tampering test runs when age 1.4 or newer is available.

## Limits

Command tests use local doubles for Restic, storage, systemd and sendmail; they are not full backup/restore integration tests. The original runtime was not installed or executed against live data during packaging. Neither server was modified. New Linux installation, end-to-end remote transfer, database import, mail delivery and complete recovery drills remain required before another operator deploys these anonymized examples.

The GitHub workflow runs the isolated tests, checks example regeneration and verifies the distribution manifest. It does not claim to validate an actual production backup.
