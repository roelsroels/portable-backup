# Changelog

## Unreleased

- Added an optional age-encrypted recovery kit with explicit file selection, service overrides, storage source checks, trusted digest verification and safe extraction to a new directory.

- Added `LOCAL_CLEAN_AFTER_CHECK` for local preparation exports. New example configurations enable cleanup after a successful check. Existing configurations without the setting keep the export.
- Added cleanup failure and interruption tests, extra Maildir examples and optional SSH and storage access controls.

- Remote mail backups now sync and export the shared Bayes database through SpamAssassin's own lock, fail on broken/empty exports, and include the personal Sieve activation link in the example configuration.
- Bayes exports run from a service-readable directory, including when the remote backup starts in a private administrator home.
- Added isolated export failure tests and restore-drill guidance.

- Remote filesystem and Docker/named-volume preparation now uses the same permanent live-rsync protection as local preparation: exit 24 warns and continues; every other nonzero status remains fatal.
- Added regression coverage for both helpers and copy paths; updated setup, operations and source-parity records.
