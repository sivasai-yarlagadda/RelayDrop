# RelayDrop v2

**Zero-dependency, offline-first local file sharing and office document approval hub for Windows LAN & Wi-Fi.**

Built with **100% Python 3 Standard Library** and plain HTML/CSS/JavaScript — **no `pip install`**, **no SQLite or external database**, and **no internet required**. Supports both lightweight native Windows startup (`start.bat`) and optional Docker deployment (`start_docker.bat` / `docker-compose.yml`).

![Python](https://img.shields.io/badge/Python-3.8%2B%20Stdlib%20Only-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero-22c55e)
![Docker](https://img.shields.io/badge/Docker-Optional-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue)

---

## What's New in Version 2.0

- **Browser Launch Setup Wizard**: No more terminal prompts on native startup. Double-click `start.bat` to open a browser setup screen where you choose **Home** or **Office** mode, custom `.local` domain, and port number.
- **Distinct Home & Office Workspaces**:
  - **Home Mode**: Warm Emerald-Teal theme with a streamlined 3-tab layout (**Quick Share**, **Track & Download**, **Admin**).
  - **Office Mode**: Royal Indigo theme with **Office Handoff**, **Instant Share**, **Track & Download** (with v2+ revision uploads), **PIN-Protected Reviewer Queue**, and **Admin Console**.
- **Admin-Only Mode & Setup Switching**: After initial launch, switching Mode, Domain, or Port is locked strictly to signed-in Admins (`adminconfig.json` with salted PBKDF2-SHA256 hashing).
- **Full Wi-Fi + Multi-IP Ethernet Support**: Detects all physical Wi-Fi and static-IP Ethernet adapters (even without a Default Gateway) while filtering out virtual/WSL/VMware/Bluetooth adapters, plus multi-NIC mDNS.
- **Optional Docker & GitHub Actions CI**: Includes `Dockerfile`, dual-profile `docker-compose.yml` (`home` and `office`), `start_docker.bat`, and automated CI testing across Python 3.10–3.12.

---

## Quick Start (Windows — Native, Recommended for Laptops)

1. **Download & Unzip** the repository anywhere on your PC (e.g., `C:\Users\YourName\RelayDrop_v2\`).
2. **Allow Firewall Once**: Right-click `allow_firewall.bat` -> **Run as administrator** and enter your port (default `8000`).
3. **Launch**: Double-click `start.bat`.
4. Your browser opens straight to the **Launch Setup** screen—pick **Home** or **Office**, choose your `.local` name and port, and click **Launch Workspace**.

For full illustrated walkthroughs, see the **[User Manual](USER_MANUAL.md)**.

---

## Running with Docker (Optional — Servers, NAS, or Isolated Instances)

```cmd
:: One-click Windows Docker launcher (auto-detects Wi-Fi & Ethernet IPs and opens browser)
start_docker.bat

:: Or run both standalone Home (port 8000) and Office (port 8080) containers side-by-side:
docker compose --profile home --profile office up -d
```

---

## Project Structure

```text
RelayDrop_v2/
├── server.py               # Multi-threaded HTTP server, multipart parser, Admin/Setup APIs
├── mdns.py                 # Pure-Python multi-NIC mDNS (RFC 6762 subset) responder
├── config.json             # Mode, port, local domain, upload folder, reviewer PIN, retention
├── adminconfig.json        # Admin username & password / PBKDF2-SHA256 hash
├── start.bat               # One-click native Windows launcher (~50 MB RAM)
├── start_docker.bat        # One-click Docker launcher for Windows
├── allow_firewall.bat      # One-time Windows Firewall inbound rule helper
├── Dockerfile              # Lightweight python:3.12-slim container image
├── docker-compose.yml      # Default wizard + isolated 'home' and 'office' profiles
├── .github/workflows/ci.yml# GitHub Actions CI (Python 3.10-3.12 tests + Docker build)
├── static/                 # 100% offline HTML/CSS/JS UI, pure-JS QR encoder, SVG logo
├── tests/test_server.py    # 6 automated zero-dependency unittest end-to-end tests
├── docs/images/            # Vector UI & architecture illustrations for USER_MANUAL.md
├── USER_MANUAL.md          # Illustrated guide for users, reviewers, and admins
├── CHANGELOG.md            # Version history (v1.0.0 -> v2.0.0)
├── CONTRIBUTING.md         # Contribution guide
├── SECURITY.md             # LAN security model & reporting policy
└── LICENSE                 # MIT License
```

---

## Configuration

| File | Key | Default | Description |
| :--- | :--- | :--- | :--- |
| `config.json` | `app_mode` | `"office"` | Active workspace (`"home"` or `"office"`) |
| `config.json` | `local_domain` | `"relaydrop"` | `.local` hostname broadcast natively via mDNS |
| `config.json` | `port` | `8000` | Listening TCP port (editable live in native UI) |
| `config.json` | `upload_dir` | `"uploads"` | Disk storage folder (supports full paths like `"D:\\RelayDrop_Uploads"`) |
| `config.json` | `reviewer_pin` | `"1234"` | PIN required for the Reviewer Queue |
| `adminconfig.json` | `admin_username` / `admin_password` | `admin` / `admin123` | Admin Console & Mode switching credentials (auto-hashed on UI change) |

---

## Running Automated Tests

```bash
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE).
