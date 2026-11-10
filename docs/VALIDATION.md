# Validation

## Completed

- Read-only retrieval of active runtime/helper/config/unit files from both installed roles.
- The 20 original-derived files have sanitized hashes in SOURCE-PARITY.json. The remote preparation entry explicitly records the subsequent live-rsync modification rather than claiming installed-source parity.
- 15 of 16 isolated regression tests pass in the current packaging environment, including Bash syntax, parity hashes, the command surface, status/snapshots aliases, 5% verification arguments, init confirmation flag, positional restore behavior, all 256 shell exit statuses for both live-rsync helpers, filesystem and named-volume call-site execution with paths containing spaces, cache defaults, original HTML mail format/escaping, email policy and pipeline structure.
- The pre-existing interactive restore menu test fails here because `/dev/tty` is unavailable to its child process. The original unmodified test fails identically. It remains enabled for Linux CI; no restore was performed.
- Original usage/report/email functions generated the synthetic examples; four PNG previews were rendered in Chromium and visually inspected.
- The curated package passed the source-identity scan and archive/manifest checks.

## Limits

Command tests use local doubles for Restic, storage, systemd and sendmail; they are not full backup/restore integration tests. The original runtime was not installed or executed against live data during packaging. Neither server was modified. New Linux installation, end-to-end remote transfer, database import, mail delivery and complete recovery drills remain required before another operator deploys these anonymized examples.

The GitHub workflow runs the isolated tests, checks example regeneration and verifies the distribution manifest. It does not claim to validate an actual production backup.
