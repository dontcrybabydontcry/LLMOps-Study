# LLMOps-Study

Open study notes, Linux sandbox scripts, and small Python CLI utilities built while moving from systems administration into self-hosted LLMOps.

Everything in this repository is meant for isolated local labs (WSL2 or disposable VMs) and uses standard library Python only.

## CLI Tools (`tools/`)

No third-party packages are required. Run with Python 3.10+.

### 1. Pre-flight repo and secret audit (`tools/env_audit.py`)

Checks `.gitignore` coverage (`.env`, `*.pem`, `*.key`), scans text files for common secret literal patterns, checks POSIX permissions on sensitive files, and optionally probes common localhost LLMOps ports (`11434` Ollama, `6333` Qdrant, `8000` vLLM, `4000` LiteLLM, `3000` Grafana, `9090` Prometheus).

```bash
python3 tools/env_audit.py --path . --no-port-scan
python3 tools/env_audit.py --path . --json
```

Exits `0` when there are no high-severity findings and `1` otherwise.

### 2. Service log triage (`tools/log_triage.py`)

Filters logs by severity or regex, masks variable values (timestamps, IPv4 addresses, hex IDs, numbers), and groups recurring error signatures.

```bash
python3 tools/log_triage.py sandbox-lab/logs/service.log
python3 tools/log_triage.py app.log --levels WARN,ERROR --tail 500 --json
```

### 3. GPU VRAM estimator (`tools/vram_calc.py`)

Rough sizing helper for quantized model weights and KV cache memory before pulling models into Ollama or vLLM. Defaults to a size-scaled heuristic when architecture dimensions are omitted, or computes exact GQA KV cache memory when `--layers`, `--kv-heads`, and `--head-dim` are provided.

```bash
python3 tools/vram_calc.py --params 8 --quant q4_k_m --ctx 8192
python3 tools/vram_calc.py --params 8 --quant fp16 --ctx 4096 --layers 32 --kv-heads 8 --head-dim 128
```

## Shell Scripts (`scripts/`)

- `scripts/host_check.sh`: read-only check of OS/kernel, CPU/RAM/disk, listening ports, `~/.ssh` permissions, and installed tooling (`git`, `python3`, `docker`, `ollama`, `nvidia-smi`).
- `scripts/create_linux_lab.sh`: creates a local `./sandbox-lab` directory with sample `.env`, log lines, and a non-executable script for practicing Linux permissions and `log_triage.py`.

## Repository Layout

```text
.
|-- .github/            # CI workflow and issue/PR templates
|-- modules/            # Practical notes for completed and upcoming modules
|-- roadmap/            # 6-month learning plan
|-- scripts/            # Read-only host check and sandbox generator
|-- tests/              # Unit tests for tools/
|-- tools/              # Stdlib-only Python CLI helpers
|-- CONTRIBUTING.md
|-- LICENSE
`-- SECURITY.md
```

## Current Progress

Honest snapshot of where things stand right now (see [roadmap/ROADMAP.md](roadmap/ROADMAP.md) and [modules/README.md](modules/README.md)):

- Completed: Prep, Month 1 (Linux filesystem, permissions, logs, processes, networking, SSH), and Week 5 (Git workflow and `.gitignore`).
- Next up: Week 6 (Docker basics, images, containers, `Dockerfile`, and `docker-compose`).
- Planned: Python/APIs, Ollama + Qdrant RAG, vLLM/LiteLLM, Prometheus/Grafana, and LLM security.

## Running Tests

```bash
python3 -m py_compile tools/*.py tests/*.py
python3 -m unittest discover -s tests -v
bash -n scripts/*.sh
```

On Windows with the Python launcher, replace `python3` with `py`.

## Contributing and License

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Released under the [MIT License](LICENSE).
