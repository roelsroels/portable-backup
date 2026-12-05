# Preparation behavior

The preparation scripts derive from anonymized installed scripts; remote live-copy handling now matches local handling. Both preserve filesystem hierarchy and capture system inventory, application exports and optional Docker volume data. The local script uses one-filesystem rsync copies; the remote helper does not add that flag. Configure separate mounted sources as needed and inspect actual coverage.

Local host config uses INCLUDE_PATHS, EXCLUDE_PATHS, EXTRA_PATHS and BACKUP_LEGACY_DOCKER_BACKUPS. Remote config uses BASE_PATHS, BACKUP_SITES, BACKUP_MAILDIR and an EXTRA_PATHS_FILE. Paths tied to specific applications/accounts have neutral placeholders; adjust them. Missing paths are skipped, exactly as installed.

Local MariaDB/MongoDB/Docker exports run when not disabled, tools exist and their services are active. Local PostgreSQL exports enumerate online clusters. Remote exports use explicit yes/no flags and client availability. Enabled but unavailable integrations can be skipped by these original conditions; review actual export contents rather than treating flags as proof of coverage.

Local and remote live copies (filesystem and Docker/named volumes) accept rsync exit 24 with a warning because source files can vanish during copying. Every other nonzero rsync code remains fatal. Completed-export transfers remain strict. Live copies do not guarantee application consistency; retain logical database dumps or quiesce applications when needed.

MariaDB logical dumps include routines/events/triggers; transactional consistency still depends on table engines and workload. PostgreSQL all-database and globals dumps are compressed separately. MongoDB's local archive export is not a point-in-time recovery system. Docker metadata can include secrets. Live volume, mail and SQLite copies need workload-specific consistency procedures. Inventory and SHA256SUMS cover exported metadata/dumps, not a complete checksum manifest of every source file.

## SpamAssassin and Sieve

Remote preparation creates `exports/spamassassin/bayes-backup.txt` using `sa-learn --sync` followed by the locked logical `--backup` export. This contains trained counts, tokens and seen-message records. Sync, export, empty-output and statistics failures abort preparation; the previous published export remains available. The file is included in `SHA256SUMS` and in the normal encrypted snapshot. `BAYES_USER` selects the service account; its default when unspecified preserves the former `spamass-milter` identity. If the tool or account is unavailable this optional integration is skipped, so verify the export exists on mail hosts.

Keep `/etc/dovecot`, `/etc/spamassassin`, the personal Sieve directory and the active `~/.dovecot.sieve` symlink in the configured paths. The example includes the activation link explicitly; backing up its target alone does not preserve activation.

For a restore drill, recover the logical export to a private temporary directory and run `sa-learn --dbpath /isolated/path/bayes --restore /restored/bayes-backup.txt`. Use the intended service identity, compare the restored `--dump magic` counts and sorted `--backup` exports, then remove only the isolated drill directory. Never run this drill against the live Bayes prefix. Restore ownership and Sieve activation links before production use.

### Optional mail-only reputation DNS

`docs/examples/mail-reputation-dns/` contains the mail-only Unbound and SpamAssassin configuration validated with Unbound 1.24.2 and SpamAssassin 4.0.2. The resolver listens only on `127.0.0.1:1053`, uses iterative IPv4 DNS queries with DNSSEC validation, and leaves the general resolver untouched. SMTP IPv6 is unaffected. Copy the files to the corresponding `/etc/unbound`, `/etc/systemd/system`, `/etc/spamassassin`, and `/etc/systemd/system/amavis.service.d` paths. Initialize `/var/lib/unbound/mail-reputation/root.key` from a current trust anchor owned by the Unbound service user; preserve it in backups as covered by the example `/var/lib/unbound` path. Validate with `unbound-checkconf`, verify provider diagnostic positive/negative lookups and DNSSEC failure handling, then enable the resolver before reloading Amavis. Check the providers' usage policies. No credentials or host-specific addresses are included in these examples.
