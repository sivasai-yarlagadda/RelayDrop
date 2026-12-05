# RelayDrop v2

**Zero-dependency, offline-first local file sharing and office document approval hub for Windows LAN & Wi-Fi.**

Built with **100% Python 3 Standard Library** and plain HTML/CSS/JavaScript — **no `pip install`**, **no SQLite or external database**, and **no internet required**.

![Python](https://img.shields.io/badge/Python-3.8%2B%20Stdlib%20Only-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero-22c55e)
![Docker](https://img.shields.io/badge/Docker-Single%20%26%20Dual%20Mode-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue)

![RelayDrop Local Network & Storage Overview](docs/images/01-lan-architecture.svg)

---

## Two Editions in One Repository

| Edition | Launcher | Ports Active | Best For |
| :--- | :--- | :--- | :--- |
| **Native Python** *(Recommended for Windows Laptops)* | `start.bat` | **One port at a time** (editable live in UI) | Fastest startup (<1s), ~50 MB RAM, native `.local` mDNS across Wi-Fi & Ethernet |
| **Docker** *(Single or Dual Simultaneous)* | `start_docker.bat` | **1 port** (`[1]` Single) **or 2 ports simultaneously** (`[2]` Home + Office side-by-side) | Isolated containers (`home_data/` & `office_data/`), 24/7 servers/NAS, and side-by-side demos |

![Docker Dual Simultaneous Mode](docs/images/07-dual-docker-tabs.svg)

---

## What's New in Version 2.0

- **Browser Launch Setup Wizard**: Zero terminal prompts on native startup (`start.bat`); choose **Home** or **Office** mode, `.local` domain, and port directly in the browser with live in-process port rebinding.
- **Distinct Home & Office Workspaces**:
  - **Home Mode**: Warm Emerald-Teal 3-tab layout (**Quick Share**, **Track & Download**, **Admin**).
  - **Office Mode**: Royal Indigo 5-tab layout (**Office Handoff**, **Instant Share**, **Track & Download** with v2+ revisions, **PIN-Protected Reviewer Queue**, and **Admin Console**).
- **Docker Single vs. Dual Simultaneous Launcher (`start_docker.bat`)**: Choose `[1]` Single Container or `[2]` Both Simultaneously (launches Home + Office in two browser tabs with an **`Open Office ↗`** / **`Open Home ↗`** companion button in the header).
- **Admin-Only Mode & Setup Switching**: After initial launch, switching Mode/Domain/Port is strictly locked to signed-in Admins (`adminconfig.json` with salted PBKDF2-SHA256 hashing).
- **Full Wi-Fi + Multi-IP Ethernet Support**: Detects all physical Wi-Fi and static-IP Ethernet adapters (even without a Default Gateway) while filtering out virtual/WSL/VMware/Bluetooth adapters.
- **Port Guide & CI**: Added **[PORTS_GUIDE.md](PORTS_GUIDE.md)** (safe ports, browser-blocked ports, and Windows free-port checks) plus GitHub Actions CI across Python 3.10–3.12 and Docker.

---

## Quick Start (Windows)

### Native Python (`start.bat`) — Single Port, Lightest & Fastest
1. Unzip `RelayDrop_v2` anywhere on your PC and set your Windows Wi-Fi/Ethernet profile to **Private**.
2. *(First time only)* Right-click `allow_firewall.bat` -> **Run as administrator** and enter your port (default `8000`).
3. Double-click **`start.bat`** -> pick **Home** or **Office**, `.local` domain, and port right in the browser.

### Docker (`start_docker.bat`) — Single or Dual Simultaneous
1. Open **Docker Desktop** and wait until it says **Engine running**.
2. Double-click **`start_docker.bat`** and select:
   - **`[1]` Single Container** (choose one port; switch Home/Office in UI)
   - **`[2]` Both Simultaneously** (choose a Home port like `8000` and an Office port like `8080`; both tabs open automatically with 1-click switching)

For full illustrated walkthroughs, see the **[User Manual](USER_MANUAL.md)** and **[Ports Guide](PORTS_GUIDE.md)**.

---

## Project Structure

```text
RelayDrop_v2/
├── server.py               # Multi-threaded HTTP server, multipart parser, Admin/Setup APIs
├── mdns.py                 # Pure-Python multi-NIC mDNS (RFC 6762 subset) responder
├── config.json             # Mode, port, local domain, upload folder, reviewer PIN, retention
├── adminconfig.json        # Admin username & password / PBKDF2-SHA256 hash
├── start.bat               # One-click native Windows launcher (single port, ~50 MB RAM)
├── start_docker.bat        # One-click Docker launcher ([1] Single or [2] Dual Simultaneous)
├── allow_firewall.bat      # One-time Windows Firewall inbound rule helper
├── Dockerfile              # Lightweight python:3.12-slim container (internal port 8000)
├── docker-compose.yml      # Single wizard + isolated 'home' and 'office' profiles
├── .gitattributes          # Preserves Windows CRLF line endings for *.bat files on GitHub
├── .github/workflows/ci.yml# GitHub Actions CI (Python 3.10-3.12 tests + Docker build)
├── static/                 # 100% offline HTML/CSS/JS UI, pure-JS QR encoder, SVG logo
├── tests/test_server.py    # 6 automated zero-dependency unittest end-to-end tests
├── docs/images/            # 7 vector UI, CMD & architecture illustrations
├── USER_MANUAL.md          # Illustrated guide for Native, Docker, Home, Office & Admin
├── PORTS_GUIDE.md          # Safe ports, browser-blocked ports & Windows free-port checks
├── CHANGELOG.md            # Version history (v1.0.0 -> v2.0.0)
├── CONTRIBUTING.md         # Contribution guide
├── SECURITY.md             # LAN security model & reporting policy
└── LICENSE                 # MIT License
```

---

## Running Automated Tests

```bash
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE).
