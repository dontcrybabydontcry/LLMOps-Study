# 02. Logs, Processes, and Services

Most troubleshooting on a Linux host comes down to reading the tail of a log, finding a stuck process, and restarting a unit cleanly.

## Reading and Searching Logs

Use `cat` when you only want to read a config without risking an accidental edit. Open `nano` (`Ctrl+O` + `Enter` to save, `Ctrl+X` to exit) only when changing a file.

```bash
cat /etc/hostname
tail -n 20 service.log
tail -f service.log          # stop with Ctrl+C
grep "ERROR" service.log
grep -i "error" service.log  # case-insensitive match
```

## Processes and Pipes

A pipe (`|`) passes stdout from one command into the next. Every running program gets a numeric PID (second column in `ps aux`).

```bash
htop                         # interactive view, press q to exit
ps aux | grep ollama
kill <PID>                   # ask the process to exit cleanly
kill -9 <PID>                # force kill if it ignores SIGTERM
```

Try `kill` before `kill -9` so services have a chance to flush logs and close sockets.

## Managing Services with `systemctl`

`start` runs a unit right now until the next reboot. `enable` turns on autostart at boot. After editing a unit config, run `restart` so it reloads settings.

```bash
systemctl status <service>
sudo systemctl start <service>
sudo systemctl restart <service>
sudo systemctl enable <service>
sudo systemctl disable <service>
```

## Grouping Repeated Errors with `log_triage.py`

When a log file repeats the same timeout or connection error across different IPs and request IDs, pipe it into [log_triage.py](../../tools/log_triage.py) to collapse duplicates:

```bash
python3 tools/log_triage.py sandbox-lab/logs/service.log
python3 tools/log_triage.py sandbox-lab/logs/service.log --levels WARN,ERROR --json
```
