# Changelog

All notable changes to **RelayDrop** are documented here.

## [2.0.0] - 2026-12-05

### Added
- **Browser Launch Setup Wizard**: Replaced terminal prompts on native startup (`start.bat`) with an in-browser setup screen to pick Home or Office mode, `.local` domain, and port number, backed by Windows-safe in-process port rebinding.
- **Distinct Home & Office Workspaces**: Warm Emerald-Teal 3-tab **Home Mode** and Royal Indigo 5-tab **Office Mode** with live theme preview and clean **Instant Share** wording inside Office workflows.
- **Docker Single & Dual Simultaneous Launcher (`start_docker.bat`)**: Interactive menu to launch either `[1]` a single container or `[2]` **both Home and Office containers simultaneously** on separate ports with isolated `home_data/` and `office_data/` folders and a 1-click **`Open Office ↗` / `Open Home ↗`** companion button in the UI.
- **Admin-Only Mode & Setup Switching**: Restricted post-launch Mode/Domain/Port changes (`POST /api/setup`) strictly to signed-in Admins (`401 Unauthorized` otherwise).
- **Multi-IP Ethernet & Multi-NIC mDNS**: Detected all physical Wi-Fi and static-IP Ethernet adapters (including internal/lab Ethernet without a Default Gateway) while filtering virtual/WSL/VMware/Bluetooth adapters, and joined mDNS multicast on every active physical interface.
- **Documentation & DevOps**: Added `PORTS_GUIDE.md`, `.gitattributes` (CRLF preservation for `.bat`), `Dockerfile` (locked internal port `8000`), dual-profile `docker-compose.yml`, `.github/workflows/ci.yml`, 7 vector illustrations in `docs/images/`, and 6 automated `unittest` cases.

## [1.0.0] - 2026-12-03

### Added
- Zero-dependency Python 3 Standard Library multi-threaded HTTP server (`server.py`) with custom `multipart/form-data` parser.
- Pure-Python mDNS responder (`mdns.py`) with custom `.local` domain support.
- Dual-mode web UI (Quick Share + Office Handoff with v2+ revisions), PIN-protected Reviewer Queue, and Admin Console (`adminconfig.json`, PBKDF2-SHA256).
- Offline pure-JS QR code generator (`static/qr.js`), custom SVG logo/favicon, Light/Dark theme, Windows scripts (`start.bat`, `allow_firewall.bat`), and illustrated `USER_MANUAL.md`.
