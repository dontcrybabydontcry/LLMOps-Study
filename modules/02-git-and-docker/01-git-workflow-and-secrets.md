# 01. Git Workflow and Keeping Secrets Out

This module covers the Git basics practiced before moving on to Docker.

## Core Snapshot Loop

Think of `.git/` as a local history folder. `git status` shows three states: unstaged (modified on disk), staged after `git add`, and committed after `git commit`.

```bash
git init
git status
git add .
git commit -m "short descriptive message"
git log --oneline
```

To undo uncommitted changes or inspect an older copy of a single file:

```bash
git restore path/to/file
git restore --source <commit-hash> path/to/file
```

## Branches for Safe Experiments

Work on risky changes inside a separate branch so `main` stays clean:

```bash
git switch -c experiment
git status
git add . && git commit -m "try new config"
git switch main
git merge experiment
```

## Protecting `.env` Files and Keys

Put passwords, tokens, and API keys inside `.env` and list `.env`, `*.pem`, and `*.key` in `.gitignore`. Ignored files stay on disk so local apps can read them, while `git add .` and `git push` skip them.

Before pushing a repo, run [env_audit.py](../../tools/env_audit.py):

```bash
python3 tools/env_audit.py --path . --no-port-scan
```

If it finds a missing `.gitignore` entry or a hardcoded key pattern, it exits with code `1`.
