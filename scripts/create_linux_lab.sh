#!/usr/bin/env bash
# Create a local sandbox directory for practicing Linux permissions, logs, and triage.
# Refuses to write outside a relative 'sandbox-lab' directory in the current folder.
set -euo pipefail

LAB_DIR="$(pwd)/sandbox-lab"

case "${LAB_DIR}" in
  "/"|"/home"|"/root"|"/etc"|"/tmp"|"/var"|"/usr")
    echo "Refusing to use unsafe path: ${LAB_DIR}" >&2
    exit 1
    ;;
esac

if [ -e "${LAB_DIR}" ]; then
  echo "Directory already exists: ${LAB_DIR}"
  echo "Remove it manually first if you want a clean reset: rm -rf ./sandbox-lab"
  exit 1
fi

mkdir -p "${LAB_DIR}/logs" "${LAB_DIR}/config" "${LAB_DIR}/bin"

cat > "${LAB_DIR}/config/.env" <<'EOF'
# Sample lab file (not a real secret)
OPENAI_API_KEY=your_key_here
OLLAMA_HOST=127.0.0.1:11434
EOF
chmod 644 "${LAB_DIR}/config/.env"

cat > "${LAB_DIR}/logs/service.log" <<'EOF'
2026-12-22 10:00:01 INFO ollama server started on 127.0.0.1:11434
2026-12-22 10:01:12 WARN slow response from 10.0.0.12 request_id=deadbeef1234
2026-12-22 10:01:45 ERROR connection refused to 10.0.0.15:6333 attempt 1
2026-12-22 10:01:50 ERROR connection refused to 10.0.0.15:6333 attempt 2
2026-12-22 10:02:03 ERROR out of memory loading model layer 24
2026-12-22 10:02:10 INFO fallback to CPU offload enabled
2026-12-22 10:03:00 ERROR connection refused to 10.0.0.18:6333 attempt 3
2026-12-22 10:03:15 CRITICAL health check failed for worker 99
EOF

cat > "${LAB_DIR}/bin/hello.sh" <<'EOF'
#!/usr/bin/env bash
echo "Sandbox script executed successfully."
EOF
chmod 644 "${LAB_DIR}/bin/hello.sh"

echo "Created sandbox at: ${LAB_DIR}"
echo "Suggested practice commands:"
echo "  chmod 600 ./sandbox-lab/config/.env"
echo "  chmod +x ./sandbox-lab/bin/hello.sh && ./sandbox-lab/bin/hello.sh"
echo "  python3 tools/log_triage.py ./sandbox-lab/logs/service.log"
