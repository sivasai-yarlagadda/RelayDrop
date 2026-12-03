# Security Policy

## Scope & Threat Model

RelayDrop is designed for **trusted local networks (home Wi-Fi and internal office LANs)**. It is **not** intended to be exposed directly to the public internet without a TLS reverse proxy (such as Caddy or Nginx) in front of it.

## Built-In Protections

- **Path Traversal Prevention**: All uploaded filenames are sanitized and file reads verify resolved paths stay strictly inside `uploads/<CODE>/` or `static/`.
- **Salted Password Hashing**: Admin passwords updated via the UI are stored as salted **PBKDF2-HMAC-SHA256** hashes (120,000 iterations) in `adminconfig.json` and checked with constant-time comparison (`hmac.compare_digest`).
- **Session Cookies & Tokens**: Admin sessions use cryptographically random 192-bit tokens (`secrets.token_hex(24)`) with `SameSite=Lax`.
- **Upload Limits & Cleanup**: Enforces `max_file_size_mb` and automatically removes expired or one-time files from disk.

## Recommended Deployment Practices

- Change the default Reviewer PIN (`1234` in `config.json`) before team use.
- Change the default Admin password (`admin123` in `adminconfig.json`) immediately after first launch.
- Never commit `uploads/`, `activity_log.csv`, or production `adminconfig.json` hashes to a public repository.

## Reporting a Vulnerability

If you discover a security issue, please open a private security advisory on GitHub or contact the repository maintainer directly rather than posting exploit details in a public issue.
