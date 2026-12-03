# RelayDrop

**Zero-dependency, offline-first local file sharing and document approval hub for Windows LAN & Wi-Fi.**

Built with **100% Python 3 Standard Library** and plain HTML/CSS/JavaScript — **no `pip install`**, **no SQLite or external database**, and **no internet connection required**.

![Python](https://img.shields.io/badge/Python-3.8%2B%20Stdlib%20Only-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero-22c55e)
![License](https://img.shields.io/badge/License-MIT-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Cross--Platform-0f172a)

---

## Why RelayDrop?

Moving files across devices on a home Wi-Fi or office LAN usually means fighting Windows shared folders (SMB), emailing files to yourself, or uploading internal documents to cloud drives. **RelayDrop** runs on one host PC and gives everyone on the same network a clean browser interface—no installs on client phones or laptops.

### Key Features

- **Dual Mode Workflow**:
  - **Quick Share (Home)**: Drop files to generate a short code (`QCK-XXXX`) and scannable offline QR code. Supports expiry (`1h`, `24h`, `7d`) and **one-time burn-after-download**.
  - **Office Handoff & Approval**: Capture Name, Employee ID, Department, Urgency, and context to generate a Tracking ID (`DOC-XXXX`). Track live status (`Pending` -> `In Review` -> `Approved` / `Needs Revision`) and submit **v2+ revised uploads** under the same ID.
- **Custom `.local` Domain Prompt**: Choose any local hostname on startup (e.g., `relaydrop.local`, `teamshare.local`). Includes a built-in **pure-Python mDNS responder** (`mdns.py`) over UDP multicast (`224.0.0.251:5353`) plus direct Wi-Fi/LAN IP fallback.
- **PIN-Protected Reviewer Queue**: Filter office submissions by status, urgency, or keyword; preview PDFs/images inline; approve or request revisions with comments.
- **Admin Console (`adminconfig.json`)**: View all active Home & Office tracks in one table, monitor disk usage, delete uploads, export `activity_log.csv`, and update admin credentials (stored with salted **PBKDF2-HMAC-SHA256** hashing).
- **Zero-Database Disk Persistence**: Every upload lives in `uploads/<CODE>/meta.json` alongside its files, and every event is appended to a human-readable `activity_log.csv`.
- **100% Offline UI**: Light/Dark theme toggle, drag-and-drop uploads, and a pure-JS Reed-Solomon QR code generator—zero external CDNs.

---

## Quick Start (Windows)

1. **Download & Unzip** this repository anywhere on your PC (e.g., `C:\Users\YourName\RelayDrop\`).
2. **Allow Firewall Once** *(first time only)*: Right-click `allow_firewall.bat` and choose **Run as administrator** so phones and other PCs on your Wi-Fi/LAN can reach port `8000`.
3. **Launch**: Double-click `start.bat`.
4. **Pick a Local Name**: Type a custom name (or press **Enter** for `relaydrop.local`). Your browser opens automatically, and the terminal prints your `.local` address and active Wi-Fi/LAN IP links.

For full walkthroughs of every tab and troubleshooting tips, see the **[User Manual](USER_MANUAL.md)**.

---

## Project Structure

```text
RelayDrop/
├── server.py            # Multi-threaded HTTP server, multipart parser, API, cleanup worker
├── mdns.py              # Pure-Python mDNS (RFC 6762 subset) UDP multicast responder
├── config.json          # Port, local domain, upload folder, reviewer PIN, retention rules
├── adminconfig.json     # Admin username & password / PBKDF2-SHA256 hash
├── start.bat            # One-click Windows launcher
├── allow_firewall.bat   # One-time Windows Firewall inbound rule helper
├── static/
│   ├── index.html       # Single-page offline web interface
│   ├── styles.css       # Light & Dark mode responsive stylesheet
│   ├── app.js           # Client logic, approval stepper, Reviewer & Admin consoles
│   ├── qr.js            # Zero-dependency pure-JS QR code encoder (GF(256) Reed-Solomon)
│   └── logo.svg         # Brand emblem & browser favicon
├── tests/
│   └── test_server.py   # Zero-dependency unittest end-to-end & mDNS test suite
├── docs/images/         # Illustrated UI & architecture examples for the User Manual
├── USER_MANUAL.md       # Illustrated step-by-step guide for users, reviewers, and admins
├── CONTRIBUTING.md      # Contribution guidelines
├── SECURITY.md          # LAN security model & reporting policy
├── CHANGELOG.md         # Release history
└── LICENSE              # MIT License
```

---

## Configuration

### App Settings (`config.json`)

| Key | Default | Description |
| :--- | :--- | :--- |
| `local_domain` | `"relaydrop"` | Default `.local` hostname broadcast on LAN |
| `port` | `8000` | Listening TCP port |
| `upload_dir` | `"uploads"` | Storage folder (supports full paths like `"D:\\RelayDrop_Uploads"`) |
| `log_file` | `"activity_log.csv"` | Human-readable CSV audit log path |
| `reviewer_pin` | `"1234"` | PIN required to unlock the Reviewer Queue |
| `max_file_size_mb` | `200` | Maximum upload payload size in MB |
| `auto_delete_after_approval_hours` | `24` | Auto-cleans approved files after N hours (`0` disables) |

### Admin Settings (`adminconfig.json`)

- **Default credentials**: Username `admin` / Password `admin123`.
- Change credentials directly inside the **Admin** tab (automatically saved as a salted PBKDF2-SHA256 hash in `adminconfig.json`), or edit `adminconfig.json` manually in Notepad.

---

## Running Automated Tests

No test runner installation needed—uses Python's built-in `unittest`:

```bash
python -m unittest discover -s tests -v
```

Tests cover Quick Share one-time burn-after-download, Office Handoff + Revision v2 + Approval loop, Admin tracks & password rotation, mDNS packet parsing/building, and Windows virtual adapter filtering.

---

## License

Released under the [MIT License](LICENSE).
