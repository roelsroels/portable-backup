# Backup access and coverage

These examples are optional. The installer leaves SSH, mounts, storage credentials and service overrides to the administrator.

## Cover every mailbox

On the source, `BACKUP_MAILDIR=yes` selects the primary example user's Maildir. Set its real path in the preparation script. Add each additional mailbox to `/etc/source-backup-extra-paths` on its own line, using the [extra paths example](../source/config/source-backup-extra-paths). The helper reads absolute paths literally and skips missing paths. Extra paths remain active even if you disable the primary Maildir switch. Check every new user explicitly.

After a scheduled backup, select the remote snapshot in `sudo backup restore` on the coordinator. Restore to a new private directory. Compare mailbox owners and the contents of `cur`, `new` and `tmp` under `filesystem/home` with the source. Check certificate and mail-signing key coverage by comparing public fingerprints without printing key material.

## Restrict the backup SSH connection

First verify the source host key independently and provision root's known_hosts entry. Check supported algorithms on both endpoints with `ssh -Q kex`. The [SSH client example](examples/backup-access/ssh_config) restricts key exchange to [OpenSSH hybrid algorithms](https://www.openssh.org/pq.html). Use only supported names, with at least one in common. This setting does not replace the authentication key.

Adapt the original hostname and remote user to match `REMOTE`. Place the rule in the coordinator's `/root/.ssh/config` before broader defaults. The rule covers preparation, rsync and remote cleanup. Check the effective settings for both the backup account and an unrelated login before scheduling a run.

```bash
sudo -H ssh -G backup-reader@source.example.invalid | grep -E '^(kexalgorithms|identitiesonly|stricthostkeychecking) '
sudo -H ssh -i /root/.ssh/source-backup -o BatchMode=yes backup-reader@source.example.invalid sudo /usr/local/sbin/source-backup-status.sh
```

## Limit local writes to the storage mount

Keep the repository tree and its parents under root control. With davfs2, use a root-mounted parent and separate child mounts for any unrelated folders that a regular user must write. Adapt this illustrative fstab layout to the actual URLs and local IDs. Do not mount a writable child over or above the repository.

```fstab
https://storage.example.invalid /mnt/backup-storage davfs rw,auto,nouser,nosuid,nodev,noexec,_netdev,uid=0,gid=0,file_mode=0600,dir_mode=0755 0 0
https://storage.example.invalid/shared /mnt/backup-storage/shared davfs rw,auto,nouser,nosuid,nodev,noexec,_netdev,uid=1000,gid=1000,file_mode=0600,dir_mode=0700 0 0
```

Keep credentials in root-owned `/etc/davfs2/secrets` with mode 0600. A separate account scoped to the shared folder limits exposure. Check for alternate clients with a full-access login in a user profile. [davfs2 permissions are local](https://manpages.debian.org/trixie/davfs2/mount.davfs.8.en.html) and cached entries may retain old ownership. Preserve any unsent files and recovery cache before changing mounts. Verify permission denial as a regular user after remounting. Other clients and privileged accounts can still modify data with their own credentials.

### Check the mounted source before a scheduled run

After initializing the repositories, compare the local `findmnt` output with the [systemd example](examples/backup-access/zz-storage.conf). Adapt the URL, mount type, options and repository path. The example expects a root-mounted FUSE volume. Copy the adapted file to `/etc/systemd/system/portable-backup@.service.d/zz-storage.conf` and reload systemd.

```bash
findmnt -rn -M /mnt/backup-storage -o SOURCE,FSTYPE,OPTIONS
sudo systemctl daemon-reload
systemctl show portable-backup@{server-a,server-b}.service -p RequiresMountsFor -p ExecStartPre
sudo backup health server-a
sudo backup health server-b
```

Check both loaded service instances. An instance override containing an empty `ExecStartPre=` clears preceding checks. Keep the guard after such overrides. The guard applies to systemd runs only. Manual commands retain their existing repository and mountpoint checks.

## Retire redundant copies

Before retiring duplicate cron jobs, restore and test the encrypted replacements. Preserve required historical files in separately tagged snapshots under a distinct archive host. Verify restored checksums before removing any originals. Keep archive snapshots outside the regular host and `portable-backup` tag selection. Use explicit snapshot IDs in recovery procedures. Check provider snapshots for older plaintext copies. Keep independent, deletion-resistant recovery copies.
