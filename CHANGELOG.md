# Changelog

All notable changes to **RelayDrop** are documented here.

## [1.0.0] - 2026-12-03

### Added
- Zero-dependency Python 3 Standard Library multi-threaded HTTP server (`server.py`) with custom `multipart/form-data` parser.
- Pure-Python mDNS responder (`mdns.py`) with interactive startup prompt for custom `.local` domains.
- Dual-mode web UI: **Quick Share (Home)** and **Office Handoff & Approval** with v2+ revision uploads.
- PIN-protected **Reviewer Queue** with inline PDF/image preview, urgency sorting, and status history.
- **Admin Console** backed by `adminconfig.json` (view all active tracks, monitor disk usage, export CSV logs, and update PBKDF2-SHA256 hashed credentials).
- Offline pure-JS QR code generator (`static/qr.js`), custom SVG logo/favicon, and Light/Dark theme toggle.
- Windows helpers (`start.bat`, `allow_firewall.bat`) and virtual/VPN adapter filtering for clean IP detection.
- Automated `unittest` end-to-end and mDNS test suite (`tests/test_server.py`).
