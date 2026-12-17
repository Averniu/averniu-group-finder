# Averniu Group Finder

**Averniu Group Finder** is a zero-dependency, multi-threaded Python 2.7 scanner that checks Roblox's Groups API for unowned, publicly joinable groups and sends instant alerts to a Discord channel via webhook.

---

## Features

- **Zero External Dependencies:** Built purely on Python 2.7's standard library (`urllib2`, `json`, `threading`).
- **Direct API Scanning:** Queries `groups.roblox.com/v1/groups/{id}` directly for faster checks and lower overhead.
- **Semaphore Thread Control:** Limits concurrent worker threads cleanly and synchronizes console output.
- **Automatic Rate-Limit Handling:** Detects HTTP `429` responses and pauses briefly to reduce IP throttling.
- **Instant Discord Alerts:** Posts claimable group links directly to your Discord webhook.

---

## Requirements

- **OS:** Windows
- **Python:** Python 2.7 (`2.7.18`)
- **Dependencies:** None (standard library only)

---

## Installation

### Option 1: Install Directly from GitHub via `pip`
```powershell
pip install git+[https://github.com/](https://github.com/)<averniu>/averniu-group-finder.git