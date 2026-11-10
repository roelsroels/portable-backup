# Changelog

## Unreleased

- Remote filesystem and Docker/named-volume preparation now uses the same permanent live-rsync protection as local preparation: exit 24 warns and continues; every other nonzero status remains fatal.
- Added regression coverage for both helpers and copy paths; updated setup, operations and source-parity records.
