# Changelog

## Unreleased

- Remote mail backups now sync and export the shared Bayes database through SpamAssassin's own lock, fail on broken/empty exports, and include the personal Sieve activation link in the example configuration.
- Added isolated export failure tests and restore-drill guidance.

- Remote filesystem and Docker/named-volume preparation now uses the same permanent live-rsync protection as local preparation: exit 24 warns and continues; every other nonzero status remains fatal.
- Added regression coverage for both helpers and copy paths; updated setup, operations and source-parity records.
