# 01. Filesystem and Permissions

These notes cover the first Linux lab sessions in WSL2 Ubuntu. The focus is avoiding destructive mistakes and protecting secrets on disk before working with containers or API keys.

## Paths in WSL2

- Home directory: `~` resolves to `/home/<user>`. Keep lab files here rather than mixing them into Windows folders when practicing Linux permissions.
- Mounted Windows drives: `/mnt/c/...` and `/mnt/d/...` expose local Windows disks inside WSL2.
- Current and parent directory: `.` means the current directory, `..` means one level up.
- Hidden files: Linux hides any file or directory whose name starts with a dot (such as `.env` or `.ssh`). Always check with `ls -la`.

## Everyday File Operations

Make a backup copy before editing a config file. `mv` handles both moving and renaming, and `rm` has no recycle bin.

```bash
ls -la
mkdir -p lab/config
cp config.conf config.conf.bak
mv old_name.conf new_name.conf
mv new_name.conf lab/config/
rm temp.txt
rm -r old_dir
```

## Octal Permissions and `chmod`

A mode string like `-rw-r--r--` shows the entry type (`-` file, `d` directory) followed by three groups: owner, group, and everyone else.

- `r` (read) = 4
- `w` (write) = 2
- `x` (execute) = 1
- `-` (denied) = 0

Two rules come up constantly when running local LLM services:

1. Lock down `.env` files and SSH private keys so only your user can read them (`600` = `rw-------`).
2. Add execute permission before running a shell script (`./script.sh` fails with `Permission denied` without `+x`).

```bash
chmod 600 .env
chmod +x ./script.sh
./script.sh
```

## Hands-On Exercise

Generate the local sandbox with [create_linux_lab.sh](../../scripts/create_linux_lab.sh), inspect the default permissions, then fix both files:

```bash
bash scripts/create_linux_lab.sh
ls -la sandbox-lab/config sandbox-lab/bin
chmod 600 sandbox-lab/config/.env
chmod +x sandbox-lab/bin/hello.sh
./sandbox-lab/bin/hello.sh
```
