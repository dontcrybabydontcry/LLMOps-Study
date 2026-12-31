# 6-Month Roadmap: Sysadmin to Self-Hosted LLMOps

Goal: by July 2027, build solid day-to-day skills in Linux, networking, Docker, Python, and security, then deploy, monitor, and protect local LLM services inside an isolated lab environment.

Pace: 1 to 1.5 hours per weekday. Weekends and public holidays off.

Safety rule: all labs run inside a personal sandbox (WSL2 or disposable local VMs). Production infrastructure is never touched.

---

## Preparation (Dec 21 - Dec 30, 2026)
- [x] Set up local lab environment (Windows 11 + WSL2 Ubuntu)
- [x] Configure code editor (VS Code-based IDE)
- [x] Set up GitHub account for syncing notes and tools across machines
- [ ] Dec 31 - Jan 10: Winter break

## Month 1 (Jan 11 - Feb 7, 2027): Linux Fundamentals
- [x] Week 1: Shell navigation, files, directories, permissions (`ls`, `cd`, `cp`, `mv`, `rm`, `chmod`)
- [x] Week 2: Viewing and searching text and logs (`cat`, `grep`, `tail`, `nano`)
- [x] Week 3: Processes, services, and autostart (`ps`, `htop`, `kill`, `systemctl`)
- [x] Week 4: Linux networking and SSH (`ip`, `ping`, `ss`, `curl`, `ssh`, `ssh-keygen`)

## Month 2 (Feb 8 - Mar 7, 2027): Git and Docker
- [x] Week 5: Git basics, branches, and `.gitignore` (`init`, `status`, `add`, `commit`, `log`, `restore`, `switch -c`)
- [ ] Week 6: Docker fundamentals (images, containers, first local runs)
- [ ] Week 7: Writing a clean `Dockerfile`
- [ ] Week 8: `docker-compose` (multi-service stacks and internal networks)

## Month 3 (Mar 8 - Apr 4, 2027): Python and APIs
- [ ] Week 9: Python core syntax (types, lists, dicts, control flow)
- [ ] Week 10: Functions, files, JSON, `venv`, and `pip`
- [ ] Week 11: HTTP and REST APIs (`GET`/`POST`, status codes, `requests`/`httpx`)
- [ ] Week 12: Practice scripts (sysadmin automation and API client)

## Month 4 (Apr 5 - May 2, 2027): Local LLMs and RAG
- [ ] Week 13: LLM fundamentals and running a local model with Ollama in Docker
- [ ] Week 14: Calling a local model from Python (OpenAI-compatible API)
- [ ] Week 15: RAG over local documents with Qdrant in Docker
- [ ] Week 16: Tool calling, agents, and MCP basics

## Month 5 (May 3 - May 30, 2027): Serving, Monitoring, and Security
- [ ] Week 17: Serving engines (vLLM) and GPU VRAM sizing
- [ ] Week 18: AI Gateway (LiteLLM) for keys, rate limits, and routing
- [ ] Week 19: Observability with Prometheus, Grafana, and Langfuse
- [ ] Week 20: AI security (OWASP Top 10 for LLM, isolated network, PII filtering, prompt injection)

## Month 6 (May 31 - Jun 30, 2027): Capstone and Documentation
- [ ] Weeks 21-22: Multi-service `docker-compose` stack for an internal document assistant
- [ ] Week 23: Network diagram, operational docs, and basic evaluation checks
- [ ] Week 24: Portfolio cleanup and technical interview prep
