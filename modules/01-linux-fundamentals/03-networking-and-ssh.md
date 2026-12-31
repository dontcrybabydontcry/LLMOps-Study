# 03. Networking and SSH

Before exposing any local model API, vector database, or dashboard on a host, check which interface it binds to and lock down remote access with SSH keys.

## Quick Network Checks

Unlike Windows, `ping` on Linux runs until interrupted. Pass `-c 3` to send three probes and stop.

```bash
ip a
ping -c 3 127.0.0.1
sudo ss -tulnp
curl http://127.0.0.1:11434/api/tags
```

Read the local address column in `ss -tulnp` carefully:

- `127.0.0.1:<port>`: loopback only. Reachable only from the same machine. Good default for local Ollama, Qdrant, or vLLM testing.
- `0.0.0.0:<port>`: listens on every network interface. Anyone who can route to the host IP can hit that port unless a firewall blocks it.

You can also run [host_check.sh](../../scripts/host_check.sh) for a read-only snapshot of interfaces, listening ports, disk space, and installed tools.

## SSH Access and Key Pairs

SSH encrypts remote administration over TCP port 22. An Ed25519 key pair has two files in `~/.ssh/`:

- `id_ed25519.pub`: public key you copy to servers or GitHub.
- `id_ed25519`: private key that stays on your machine with mode `600`. Never share or commit it.

```bash
ssh-keygen -t ed25519 -C "lab-workstation"
chmod 600 ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub
ssh user@server-ip
```
