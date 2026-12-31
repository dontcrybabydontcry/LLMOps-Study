#!/usr/bin/env bash
# Read-only host check for Linux and WSL2 machines before setting up local LLM tools.
set -euo pipefail

echo "=== Host ==="
hostname
uname -srm

echo ""
echo "=== CPU / RAM / Disk ==="
if command -v nproc >/dev/null 2>&1; then
  echo "CPU cores: $(nproc)"
fi
if command -v free >/dev/null 2>&1; then
  free -h
fi
df -h /

echo ""
echo "=== Listening TCP/UDP Ports ==="
if command -v ss >/dev/null 2>&1; then
  ss -tuln
elif command -v netstat >/dev/null 2>&1; then
  netstat -tuln
else
  echo "Neither 'ss' nor 'netstat' is installed."
fi

echo ""
echo "=== SSH Key Permissions (~/.ssh) ==="
if [ -d "${HOME}/.ssh" ]; then
  ls -la "${HOME}/.ssh"
else
  echo "No ~/.ssh directory found."
fi

echo ""
echo "=== Tooling ==="
for cmd in git python3 docker ollama nvidia-smi; do
  if command -v "${cmd}" >/dev/null 2>&1; then
    echo "  [ok] ${cmd}: $(command -v "${cmd}")"
  else
    echo "  [missing] ${cmd}"
  fi
done
