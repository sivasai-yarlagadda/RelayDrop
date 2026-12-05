# Changelog

All notable changes to **RelayDrop** are documented here.

## [2.0.0] - 2026-12-05

### Added
- **Browser Launch Setup Wizard**: Replaced terminal prompts on native startup with an in-browser setup screen to pick Home or Office mode, `.local` domain, and port number.
- **Distinct Home & Office Themes**: Added warm Emerald-Teal 3-tab **Home Mode** and Royal Indigo 5-tab **Office Mode** with live theme preview and clean **Instant Share** wording inside Office workflows.
- **Admin-Only Mode & Setup Switching**: Restricted post-launch Mode/Domain/Port changes (`POST /api/setup`) strictly to signed-in Admins (`401 Unauthorized` otherwise).
- **Multi-IP Ethernet & Multi-NIC mDNS**: Detected all physical Wi-Fi and static-IP Ethernet adapters (including lab/internal Ethernet without a Default Gateway) while filtering virtual/WSL/VMware/Bluetooth adapters, and joined mDNS multicast on every active physical interface.
- **Optional Docker & GitHub Actions CI**: Added `Dockerfile`, dual-profile `docker-compose.yml` (`home` & `office`), `start_docker.bat`, `.dockerignore`, and `.github/workflows/ci.yml`.
- **Automated Tests**: Expanded `unittest` suite to 6 end-to-end tests covering Home/Office mode switching and Admin-only setup protection.

## [1.0.0] - 2026-12-03

### Added
- Zero-dependency Python 3 Standard Library multi-threaded HTTP server (`server.py`) with custom `multipart/form-data` parser.
- Pure-Python mDNS responder (`mdns.py`) with custom `.local` domain support.
- Dual-mode web UI (Quick Share + Office Handoff with v2+ revisions), PIN-protected Reviewer Queue, and Admin Console (`adminconfig.json`, PBKDF2-SHA256).
- Offline pure-JS QR code generator (`static/qr.js`), custom SVG logo/favicon, Light/Dark theme, Windows scripts (`start.bat`, `allow_firewall.bat`), and illustrated `USER_MANUAL.md`.
