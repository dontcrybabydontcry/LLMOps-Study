# Security Policy

## Scope

Everything in this repository is meant for isolated local environments (WSL2, local VMs, or personal lab machines). Do not run lab scripts or port checks against production systems or hosts you do not own or administer.

## Reporting a Vulnerability

If you find a real bug or security issue in any script or tool in this repo (for example, unsafe path handling in `scripts/create_linux_lab.sh` or missed secret patterns in `tools/env_audit.py`), please avoid posting exploit details in a public issue.

Open a private security advisory through the repository's GitHub Security tab instead, and include:

- The affected file and line or command.
- Steps to reproduce the issue locally.
- What behavior you expected instead.

Do not include real API keys, tokens, or private infrastructure details in any report.
