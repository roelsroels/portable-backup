# Encrypted coordinator recovery kit

Use this optional kit to regain access to the repositories if the coordinator is lost. It contains selected credentials, scripts and configuration. It does not contain the backed-up data. Keep an encrypted copy accessible without first logging in to the storage that it unlocks.

## Generate a key away from the coordinator

Use [age 1.4 or newer](https://github.com/FiloSottile/age/releases) on a trusted recovery computer. The default identity uses hybrid ML-KEM-768 and X25519. Work outside the project directory.

```bash
umask 077
age-keygen -o recovery-key.txt
age-keygen -y recovery-key.txt > recovery-recipient.txt
```

Store the private identity `recovery-key.txt` in a password vault or other protected offline location. Transfer only the public `recovery-recipient.txt` to the coordinator. Verify the public file against the original before use. Anyone who can replace it can redirect future exports.

## Prepare and export

The coordinator installer installs `bin/backup-recovery`. There is no automatic export. Use Python 3.9+, util-linux and age 1.4+ on Linux. As root, install the public recipient and adapt the [sample configuration](../config/recovery.example.json).

```bash
sudo install -m 600 recovery-recipient.txt /etc/portable-backup/recovery-recipient.txt
sudo install -m 600 config/recovery.example.json /etc/portable-backup/recovery.json
sudoedit /etc/portable-backup/recovery.json
findmnt -rn -o SOURCE -M /mnt/backup-storage
```

- Set the exact source reported by findmnt. The mount and existing destination must be root-owned and protected against non-root writes. Check the mount before creating the destination.
- Select only essential root-owned regular files in trusted directories, using canonical absolute paths. Missing required files, symlinks and group or world writable inputs fail the export. List critical overrides explicitly. Additional `.conf` files in the named drop-in directories are included if present.
- Adapt both line filters to the real mount and credential format. Each selects complete matching lines and must match at least one. Check for omitted entries, including any submounts. For another storage backend replace the WebDAV files and filters together.
- Include helper scripts, SSH known hosts and the exact keys needed to read the backups. Do not select the age private key. Keep the payload under 16 MiB. The program builds the archive in memory. Use a trusted host with protected swap.

```bash
sudo /opt/portable-backup/bin/backup-recovery create /etc/portable-backup/recovery.json
```

Record the printed SHA-256 digest and filename in a trusted location independent of the archive. Keep the digest from the export itself. The adjacent checksum file helps detect accidental damage but can be replaced along with the ciphertext. Anyone with the public recipient can produce a different encrypted package.

## Verify and recover

Obtain the recovery tool from a trusted copy of this project. In a private directory on encrypted storage, set `KIT` to the archive path and `DIGEST` to the independently recorded hash. Run as an ordinary user on the recovery computer.

```bash
umask 077
python3 bin/backup-recovery unpack "$KIT" recovered \
  --identity recovery-key.txt --sha256 "$DIGEST"
```

The command checks the trusted digest, decrypts and authenticates the ciphertext, checks the embedded file manifest, and extracts to a new directory. It rejects links and unsafe member names. Recovered files are private. The manifest records original modes and SHA-256 values. Review the files, ownership and mount entries before merging into a replacement system. Recreate command links and enable timers only after verifying access.

If the helper is unavailable, verify the trusted digest first, then use `age -d -i recovery-key.txt "$KIT" | tar -tzf -` with shell pipe failure checking to inspect the archive. Decrypt only on a trusted machine. Do not extract straight into the filesystem root.

Test repository access with the recovered password files and restore a small file into a fresh private directory. Use explicit snapshot IDs. Never initialize a repository during recovery. Remove temporary plaintext when finished. Refresh this kit after configuration or credential changes and verify the replacement before retiring a previous copy.
