# Contributing

Fixes for typos, clearer lab steps, and small improvements to the CLI tools are welcome.

## Local Setup

The tools use Python 3.10+ standard library only. No virtual environment or third-party packages are needed to run them or their tests.

Run the test suite from the repository root:

```bash
python3 -m unittest discover -s tests -v
```

On Windows with the Python launcher:

```powershell
py -m unittest discover -s tests -v
```

Check Bash script syntax before opening a pull request:

```bash
bash -n scripts/*.sh
```

## Guidelines

- Keep `tools/` dependency-free (Python stdlib only).
- Keep `scripts/` readable and safe to run inside a local sandbox or WSL2 shell.
- Add or update unit tests in `tests/` when changing behavior in `tools/`.
- Do not commit real `.env` files, API keys, host IPs, or internal configs.
- Keep notes and docs practical and concise.
