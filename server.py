#!/usr/bin/env python3
"""
RelayDrop - Zero-Dependency Office Document Handoff & Home Quick Share Server
Uses ONLY the Python 3 Standard Library. No pip packages, no SQLite, no external servers.
Stores each upload in its own folder under uploads/<CODE>/ with a human-readable meta.json
and appends all events to activity_log.csv.
"""

import argparse
import csv
import datetime
import hashlib
import hmac
import secrets
import ipaddress
import json
import mimetypes
import os
import platform
import random
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from mdns import MDNSResponder

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
STATIC_DIR = BASE_DIR / "static"

DEFAULT_CONFIG = {
    "host": "0.0.0.0",
    "port": 8000,
    "local_domain": "relaydrop",
    "app_mode": "office",
    "upload_dir": "uploads",
    "log_file": "activity_log.csv",
    "reviewer_pin": "1234",
    "max_file_size_mb": 200,
    "default_expiry_hours": 24,
    "auto_delete_after_approval_hours": 24,
    "cleanup_interval_minutes": 15,
}

mimetypes.add_type("image/svg+xml", ".svg")
STORAGE_LOCK = threading.RLock()
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
URGENCY_RANK = {"Urgent": 4, "High": 3, "Normal": 2, "Low": 1}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            if isinstance(user_cfg, dict):
                cfg.update(user_cfg)
        except Exception as exc:
            print(f"[WARN] Could not parse config.json ({exc}); using defaults.")
    else:
        save_config(cfg)
    return cfg


def save_config(cfg: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


CONFIG = load_config()

ADMIN_CONFIG_PATH = BASE_DIR / "adminconfig.json"
DEFAULT_ADMIN_CONFIG = {
    "admin_username": "admin",
    "admin_password": "admin123",
    "allow_password_change_in_ui": True,
}
ADMIN_SESSIONS = set()


def hash_password(password: str, salt: str = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    if not stored:
        return False
    if stored.startswith("pbkdf2_sha256$"):
        parts = stored.split("$")
        if len(parts) != 3:
            return False
        _, salt, expected_hex = parts
        candidate = hash_password(password, salt)
        return hmac.compare_digest(candidate, stored)
    return hmac.compare_digest(password, stored)


def load_admin_config():
    cfg = dict(DEFAULT_ADMIN_CONFIG)
    if ADMIN_CONFIG_PATH.exists():
        try:
            with open(ADMIN_CONFIG_PATH, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            if isinstance(user_cfg, dict):
                cfg.update(user_cfg)
        except Exception as exc:
            print(f"[WARN] Could not parse adminconfig.json ({exc}); using defaults.")
    else:
        save_admin_config(cfg)
    return cfg


def save_admin_config(cfg: dict):
    with STORAGE_LOCK:
        tmp = ADMIN_CONFIG_PATH.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        os.replace(tmp, ADMIN_CONFIG_PATH)


def check_admin_credentials(username: str, password: str) -> bool:
    cfg = load_admin_config()
    expected_user = str(cfg.get("admin_username", "admin")).strip()
    if username.strip().lower() != expected_user.lower():
        return False
    if cfg.get("admin_password_hash"):
        return verify_password(password, str(cfg["admin_password_hash"]))
    return verify_password(password, str(cfg.get("admin_password", "admin123")))

ACTIVE_MDNS_DOMAIN = f"{CONFIG.get('local_domain', 'dochub')}.local"
MDNS_ACTIVE = False
MDNS_RESPONDER = None
SERVER_REF = None
SETUP_COMPLETED = False
IN_DOCKER = os.environ.get("RELAYDROP_IN_DOCKER", "").lower() in ("1", "true", "yes")


def is_host_or_docker_gateway(client_ip: str) -> bool:
    if client_ip in ("127.0.0.1", "::1", "localhost"):
        return True
    # Also treat requests originating from any of this host PC's own Wi-Fi or Ethernet IPs as host
    try:
        own_ips = {i["ip"] for i in detect_network_interfaces()}
        if client_ip in own_ips:
            return True
    except Exception:
        pass
    if IN_DOCKER:
        # Docker Desktop on Windows/Mac forwards localhost via bridge gateway IPs (e.g. 172.x.x.1, 192.168.65.x)
        if client_ip.startswith("172.") or client_ip.startswith("192.168.65.") or client_ip.endswith(".1"):
            return True
    return False




def restart_mdns(domain_label: str):
    global ACTIVE_MDNS_DOMAIN, MDNS_ACTIVE, MDNS_RESPONDER
    if MDNS_RESPONDER is not None:
        try:
            MDNS_RESPONDER.stop()
        except Exception:
            pass
    mdns = MDNSResponder(
        domain_label,
        lambda: [i["ip"] for i in detect_network_interfaces()],
    )
    MDNS_RESPONDER = mdns
    ACTIVE_MDNS_DOMAIN = mdns.hostname
    MDNS_ACTIVE = mdns.start()
    return MDNS_ACTIVE


PENDING_REBIND_PORT = None


def schedule_port_restart(new_port: int):
    global PENDING_REBIND_PORT
    PENDING_REBIND_PORT = int(new_port)

    def _do_shutdown():
        time.sleep(0.25)
        if SERVER_REF is not None:
            try:
                SERVER_REF.shutdown()
            except Exception:
                pass

    threading.Thread(target=_do_shutdown, daemon=True).start()

def resolve_path(path_str: str) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    return (BASE_DIR / p).resolve()


UPLOAD_DIR = resolve_path(CONFIG["upload_dir"])
LOG_FILE = resolve_path(CONFIG["log_file"])
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def iso_now() -> str:
    return utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(ts: str):
    if not ts:
        return None
    try:
        return datetime.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc
        )
    except ValueError:
        return None


def sanitize_filename(name: str) -> str:
    name = os.path.basename(name or "file")
    name = re.sub(r"[^\w.\- ()]", "_", name).strip(" .")
    return name[:160] or "file"


def sanitize_domain_label(raw: str) -> str:
    raw = (raw or "").strip().lower()
    if raw.endswith(".local"):
        raw = raw[:-6]
    cleaned = re.sub(r"[^a-z0-9\-]", "", raw).strip("-")
    return cleaned[:40] or "relaydrop"


def generate_code(mode: str) -> str:
    prefix = "DOC" if mode == "office" else "QCK"
    for _ in range(100):
        suffix = "".join(random.choices(CODE_ALPHABET, k=4))
        code = f"{prefix}-{suffix}"
        if not (UPLOAD_DIR / code).exists():
            return code
    suffix = "".join(random.choices(CODE_ALPHABET, k=6))
    return f"{prefix}-{suffix}"


def append_csv_log(event: str, code: str, mode: str, actor: str, details: str, client_ip: str):
    with STORAGE_LOCK:
        file_exists = LOG_FILE.exists()
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(
                    ["Timestamp (UTC)", "Event", "Tracking ID", "Mode", "Actor", "Client IP", "Details"]
                )
            writer.writerow([iso_now(), event, code, mode, actor, client_ip, details])


VIRTUAL_ADAPTER_KEYWORDS = (
    "vmware", "vmnet", "virtualbox", "vbox", "virtual", "vethernet",
    "wsl", "hyper-v", "docker", "bluetooth", "loopback", "tailscale",
    "zerotier", "vpn", "wireguard", "tap", "tun", "npcap", "pseudo",
    "host-only", "radmin", "hamachi", "nordlynx", "cisco", "fortinet",
)


def parse_windows_ipconfig(out: str):
    """Parses Windows ipconfig output, filtering virtual/VPN adapters and preferring active gateways."""
    adapters = []
    current = None
    for raw_line in out.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if raw_line and not raw_line[0].isspace() and ":" in raw_line:
            if current:
                adapters.append(current)
            name = raw_line.rstrip(":").strip()
            low = name.lower()
            is_virtual = any(k in low for k in VIRTUAL_ADAPTER_KEYWORDS)
            kind = "wifi" if any(k in low for k in ("wi-fi", "wifi", "wireless", "wlan")) else "lan"
            current = {"name": name, "kind": kind, "is_virtual": is_virtual, "ips": [], "has_gateway": False}
        elif current is not None:
            low_line = line.lower()
            if "ipv4" in low_line and ":" in line:
                ip_val = line.split(":", 1)[1].strip().replace("(Preferred)", "").strip()
                if ip_val and not ip_val.startswith("127.") and not ip_val.startswith("169.254."):
                    current["ips"].append(ip_val)
            elif "default gateway" in low_line and ":" in line:
                gw = line.split(":", 1)[1].strip()
                if gw and any(ch.isdigit() for ch in gw):
                    current["has_gateway"] = True
    if current:
        adapters.append(current)

    # Keep ALL physical non-virtual adapters (both Wi-Fi and static-IP Ethernet without gateway)
    physical = [a for a in adapters if not a["is_virtual"] and a["ips"]]
    # Sort Wi-Fi / gateway adapters first, then Ethernet static IPs
    physical.sort(key=lambda a: (0 if a["has_gateway"] else 1, 0 if a["kind"] == "wifi" else 1))

    interfaces = []
    seen_ips = set()
    for a in physical:
        for ip_val in a["ips"]:
            if ip_val not in seen_ips:
                seen_ips.add(ip_val)
                subnet = str(ipaddress.ip_network(f"{ip_val}/24", strict=False))
                interfaces.append({"name": a["name"], "kind": a["kind"], "ip": ip_val, "subnet": subnet})
    return interfaces


def detect_network_interfaces():
    """
    Returns a list of dicts: [{"name": str, "kind": "wifi"|"lan", "ip": str, "subnet": str}]
    Works natively on Windows via ipconfig (filtering out virtual/VM adapters), with socket fallback.
    """
    interfaces = []
    seen_ips = set()

    if platform.system().lower() == "windows":
        try:
            out = subprocess.check_output(
                ["ipconfig"], stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="ignore"
            )
            interfaces = parse_windows_ipconfig(out)
            seen_ips = {i["ip"] for i in interfaces}
        except Exception:
            pass

    if not interfaces:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.connect(("10.255.255.255", 1))
                ip_val = s.getsockname()[0]
            finally:
                s.close()
            if ip_val and not ip_val.startswith("127."):
                seen_ips.add(ip_val)
                subnet = str(ipaddress.ip_network(f"{ip_val}/24", strict=False))
                interfaces.append({"name": "Primary Network", "kind": "wifi", "ip": ip_val, "subnet": subnet})
        except Exception:
            pass

        try:
            for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
                ip_val = info[4][0]
                if ip_val and not ip_val.startswith("127.") and ip_val not in seen_ips:
                    seen_ips.add(ip_val)
                    subnet = str(ipaddress.ip_network(f"{ip_val}/24", strict=False))
                    interfaces.append({"name": "Local Network", "kind": "lan", "ip": ip_val, "subnet": subnet})
        except Exception:
            pass

    return interfaces


def check_network_allowed(allowed_network: str, client_ip: str):
    if allowed_network == "any" or not allowed_network:
        return True, ""
    if client_ip in ("127.0.0.1", "::1", "localhost"):
        return True, ""

    interfaces = detect_network_interfaces()
    wifi_subnets = {i["subnet"] for i in interfaces if i["kind"] == "wifi"}
    lan_subnets = {i["subnet"] for i in interfaces if i["kind"] == "lan"}

    if not wifi_subnets or not lan_subnets or wifi_subnets == lan_subnets:
        return True, ""

    try:
        ip_obj = ipaddress.ip_address(client_ip)
    except ValueError:
        return True, ""

    target_subnets = wifi_subnets if allowed_network == "wifi" else lan_subnets
    for net_str in target_subnets:
        if ip_obj in ipaddress.ip_network(net_str, strict=False):
            return True, ""

    label = "Wi-Fi" if allowed_network == "wifi" else "Wired LAN"
    return False, f"This upload is restricted to {label} network access only."


def load_meta(code: str):
    code = code.strip().upper()
    if not re.match(r"^[A-Z0-9\-]{3,20}$", code):
        return None
    meta_path = UPLOAD_DIR / code / "meta.json"
    if not meta_path.exists():
        return None
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save_meta(code: str, meta: dict):
    folder = UPLOAD_DIR / code
    folder.mkdir(parents=True, exist_ok=True)
    tmp_path = folder / "meta.json.tmp"
    final_path = folder / "meta.json"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    os.replace(tmp_path, final_path)


def is_expired(meta: dict) -> bool:
    exp = parse_iso(meta.get("expires_at", ""))
    if exp and utc_now() >= exp:
        return True
    return False


def delete_upload_folder(code: str, reason: str, actor: str = "System", client_ip: str = "127.0.0.1"):
    with STORAGE_LOCK:
        folder = UPLOAD_DIR / code
        meta = load_meta(code) or {}
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)
            append_csv_log("DELETED", code, meta.get("mode", "unknown"), actor, reason, client_ip)
            return True
        return False


def run_cleanup_once():
    now = utc_now()
    auto_del_hrs = float(CONFIG.get("auto_delete_after_approval_hours", 24))
    with STORAGE_LOCK:
        if not UPLOAD_DIR.exists():
            return
        for entry in list(UPLOAD_DIR.iterdir()):
            if not entry.is_dir():
                continue
            meta_path = entry / "meta.json"
            if not meta_path.exists():
                continue
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    meta = json.load(f)
            except Exception:
                continue

            code = meta.get("code", entry.name)
            if is_expired(meta):
                delete_upload_folder(code, "Expired automatically")
                continue

            if auto_del_hrs > 0 and meta.get("status") == "Approved":
                approved_at = parse_iso(meta.get("reviewed_at", ""))
                if approved_at and (now - approved_at).total_seconds() >= auto_del_hrs * 3600:
                    delete_upload_folder(code, f"Auto-cleaned {auto_del_hrs:g}h after approval")


def cleanup_worker():
    interval = max(1, int(CONFIG.get("cleanup_interval_minutes", 15))) * 60
    while True:
        try:
            run_cleanup_once()
        except Exception as exc:
            print(f"[WARN] Cleanup error: {exc}")
        time.sleep(interval)


def parse_multipart(content_type: str, body: bytes):
    """
    Pure-Python multipart/form-data parser (works on Python 3.8 through 3.14+).
    """
    m = re.search(r'boundary=(?:"([^"]+)"|([^;\s]+))', content_type, re.IGNORECASE)
    if not m:
        raise ValueError("Missing multipart boundary")
    boundary = (m.group(1) or m.group(2)).encode("utf-8")
    delimiter = b"--" + boundary

    parts = body.split(delimiter)
    fields = {}
    files = []

    for part in parts[1:]:
        if part.startswith(b"--"):
            break
        if part.startswith(b"\r\n"):
            part = part[2:]
        if part.endswith(b"\r\n"):
            part = part[:-2]

        header_end = part.find(b"\r\n\r\n")
        if header_end == -1:
            continue
        raw_headers = part[:header_end].decode("utf-8", errors="replace")
        payload = part[header_end + 4 :]

        disp_match = re.search(
            r'Content-Disposition:\s*form-data;\s*name="([^"]+)"(?:;\s*filename="([^"]*)")?',
            raw_headers,
            re.IGNORECASE,
        )
        if not disp_match:
            continue
        field_name = disp_match.group(1)
        filename = disp_match.group(2)

        if filename is not None:
            if filename == "" and len(payload) == 0:
                continue
            ct_match = re.search(r"Content-Type:\s*([^\r\n]+)", raw_headers, re.IGNORECASE)
            part_ct = ct_match.group(1).strip() if ct_match else "application/octet-stream"
            files.append({"field": field_name, "filename": filename, "content_type": part_ct, "data": payload})
        else:
            fields[field_name] = payload.decode("utf-8", errors="replace").strip()

    return fields, files


class QuietThreadingHTTPServer(ThreadingHTTPServer):
    """Suppresses harmless Windows WinError 10053/10054 browser pre-connect aborts."""
    daemon_threads = True

    def handle_error(self, request, client_address):
        _, exc_value, _ = sys.exc_info()
        if isinstance(exc_value, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


class RelayDropHandler(BaseHTTPRequestHandler):
    server_version = "RelayDrop/1.0"

    def handle(self):
        try:
            super().handle()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def log_message(self, format, *args):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] {self.address_string()} - {format % args}")

    def send_json(self, data: dict, status: int = HTTPStatus.OK):
        raw = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def send_error_json(self, message: str, status: int = HTTPStatus.BAD_REQUEST):
        self.send_json({"error": message}, status=status)

    def read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0"))
        max_bytes = int(CONFIG.get("max_file_size_mb", 200)) * 1024 * 1024 + (2 * 1024 * 1024)
        if length <= 0:
            return b""
        if length > max_bytes:
            raise OverflowError(f"Upload exceeds limit of {CONFIG.get('max_file_size_mb', 200)} MB.")
        return self.rfile.read(length)

    def check_admin_token(self, qs: dict = None) -> bool:
        token = self.headers.get("X-Admin-Token", "").strip()
        if not token:
            cookie_hdr = self.headers.get("Cookie", "")
            for part in cookie_hdr.split(";"):
                if "=" in part:
                    ck, cv = part.strip().split("=", 1)
                    if ck.strip() == "relaydrop_admin":
                        token = cv.strip()
                        break
        if not token and qs:
            token = (qs.get("token", [""])[0] or "").strip()
        return bool(token) and token in ADMIN_SESSIONS

    def check_reviewer_pin(self) -> bool:
        expected = str(CONFIG.get("reviewer_pin", "1234"))
        provided = self.headers.get("X-Reviewer-Pin", "")
        return bool(provided) and provided == expected

    def serve_static_file(self, rel_path: str):
        clean = os.path.normpath(rel_path).lstrip(os.sep).lstrip("/")
        target = (STATIC_DIR / clean).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return
        mime, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        is_text = (mime or "").startswith("text/") or mime in ("application/javascript", "application/json")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime}; charset=utf-8" if is_text else (mime or "application/octet-stream"))
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    # ---------- GET ROUTES ----------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            return self.serve_static_file("index.html")
        if path == "/favicon.ico":
            return self.serve_static_file("logo.svg")
        if path.startswith("/static/"):
            return self.serve_static_file(path[len("/static/") :])

        if path == "/api/info":
            return self.handle_info()

        if path.startswith("/api/track/"):
            code = urllib.parse.unquote(path[len("/api/track/") :]).strip().upper()
            return self.handle_track(code)

        if path.startswith("/api/download/"):
            parts = path[len("/api/download/") :].split("/")
            if len(parts) == 3:
                code = urllib.parse.unquote(parts[0]).strip().upper()
                version_str = urllib.parse.unquote(parts[1])
                stored_name = urllib.parse.unquote(parts[2])
                inline = qs.get("inline", ["0"])[0] == "1"
                return self.handle_download(code, version_str, stored_name, inline)
            return self.send_error_json("Invalid download URL", HTTPStatus.BAD_REQUEST)

        if path == "/api/reviewer/queue":
            return self.handle_reviewer_queue(qs)

        if path == "/api/reviewer/logs":
            return self.handle_reviewer_logs()

        if path == "/api/admin/tracks":
            return self.handle_admin_tracks(qs)

        if path == "/api/admin/logs":
            return self.handle_admin_logs()

        self.send_error_json("Not found", HTTPStatus.NOT_FOUND)

    # ---------- POST ROUTES ----------
    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/setup":
            return self.handle_setup()

        if path == "/api/upload":
            return self.handle_upload()

        if path.startswith("/api/revise/"):
            code = urllib.parse.unquote(path[len("/api/revise/") :]).strip().upper()
            return self.handle_revise(code)

        if path == "/api/reviewer/auth":
            return self.handle_reviewer_auth()

        if path.startswith("/api/reviewer/decide/"):
            code = urllib.parse.unquote(path[len("/api/reviewer/decide/") :]).strip().upper()
            return self.handle_reviewer_decide(code)

        if path == "/api/admin/auth":
            return self.handle_admin_auth()

        if path == "/api/admin/change-password":
            return self.handle_admin_change_password()

        self.send_error_json("Not found", HTTPStatus.NOT_FOUND)

    # ---------- DELETE ROUTES ----------
    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/admin/delete/"):
            if not self.check_admin_token():
                return self.send_error_json("Admin authentication required", HTTPStatus.UNAUTHORIZED)
            code = urllib.parse.unquote(path[len("/api/admin/delete/") :]).strip().upper()
            ok = delete_upload_folder(code, "Deleted by admin", "Admin", self.client_address[0])
            if not ok:
                return self.send_error_json("Tracking ID not found", HTTPStatus.NOT_FOUND)
            return self.send_json({"ok": True, "code": code})

        if path.startswith("/api/reviewer/delete/"):
            if not self.check_reviewer_pin():
                return self.send_error_json("Invalid Reviewer PIN", HTTPStatus.UNAUTHORIZED)
            code = urllib.parse.unquote(path[len("/api/reviewer/delete/") :]).strip().upper()
            ok = delete_upload_folder(code, "Deleted by reviewer", "Reviewer", self.client_address[0])
            if not ok:
                return self.send_error_json("Tracking ID not found", HTTPStatus.NOT_FOUND)
            return self.send_json({"ok": True, "code": code})

        self.send_error_json("Not found", HTTPStatus.NOT_FOUND)

    # ---------- HANDLERS ----------
    def handle_info(self):
        env_pub_port = os.environ.get("RELAYDROP_PUBLIC_PORT", "").strip()
        port = int(env_pub_port) if (IN_DOCKER and env_pub_port.isdigit()) else int(CONFIG["port"])
        hostname = socket.gethostname()
        env_host_ips = os.environ.get("RELAYDROP_HOST_IPS", "").strip()
        env_host_ip = os.environ.get("RELAYDROP_HOST_IP", "").strip()
        if IN_DOCKER and env_host_ips:
            interfaces = []
            for entry in env_host_ips.split(","):
                entry = entry.strip()
                if not entry:
                    continue
                if ":" in entry:
                    kind, ip_val = entry.split(":", 1)
                else:
                    kind, ip_val = "lan", entry
                kind = "wifi" if kind.strip().lower() == "wifi" else "lan"
                ip_val = ip_val.strip()
                if ip_val:
                    interfaces.append({"name": "Host Wi-Fi" if kind == "wifi" else "Host Ethernet", "kind": kind, "ip": ip_val, "subnet": ""})
        elif IN_DOCKER and env_host_ip:
            interfaces = [{"name": "Host Network", "kind": "wifi", "ip": env_host_ip, "subnet": ""}]
        else:
            interfaces = detect_network_interfaces()
        urls = []
        for iface in interfaces:
            urls.append(
                {
                    "name": iface["name"],
                    "kind": iface["kind"],
                    "ip": iface["ip"],
                    "url": f"http://{iface['ip']}:{port}" if port != 80 else f"http://{iface['ip']}",
                }
            )
        pc_url = f"http://{hostname}:{port}" if port != 80 else f"http://{hostname}"
        local_domain_url = f"http://{ACTIVE_MDNS_DOMAIN}:{port}" if port != 80 else f"http://{ACTIVE_MDNS_DOMAIN}"
        wifi_subnets = {i["subnet"] for i in interfaces if i["kind"] == "wifi"}
        lan_subnets = {i["subnet"] for i in interfaces if i["kind"] == "lan"}
        distinct_subnets = bool(wifi_subnets and lan_subnets and wifi_subnets != lan_subnets)

        self.send_json(
            {
                "hostname": hostname,
                "pc_url": pc_url,
                "local_domain": ACTIVE_MDNS_DOMAIN,
                "local_domain_url": local_domain_url,
                "mdns_active": MDNS_ACTIVE,
                "port": port,
                "upload_dir": str(UPLOAD_DIR),
                "max_file_size_mb": CONFIG.get("max_file_size_mb", 200),
                "interfaces": urls,
                "distinct_wifi_lan_subnets": distinct_subnets,
                "app_mode": CONFIG.get("app_mode", "office"),
                "setup_required": not SETUP_COMPLETED,
                "is_host_client": is_host_or_docker_gateway(self.client_address[0]),
                "in_docker": IN_DOCKER,
                "companion_label": os.environ.get("RELAYDROP_COMPANION", "").split("|")[0] if "|" in os.environ.get("RELAYDROP_COMPANION", "") else "",
                "companion_port": os.environ.get("RELAYDROP_COMPANION", "").split("|")[1] if "|" in os.environ.get("RELAYDROP_COMPANION", "") else "",
            }
        )


    def handle_setup(self):
        global SETUP_COMPLETED
        is_host = is_host_or_docker_gateway(self.client_address[0])
        is_admin = self.check_admin_token()
        if SETUP_COMPLETED:
            if not is_admin:
                return self.send_error_json(
                    "Only a signed-in Admin can change Mode, Domain, or Port.",
                    HTTPStatus.UNAUTHORIZED,
                )
        else:
            if not is_host and not is_admin:
                return self.send_error_json(
                    "Initial setup must be completed from the host PC or by an Admin.",
                    HTTPStatus.FORBIDDEN,
                )
        try:
            data = json.loads(self.read_body().decode("utf-8") or "{}")
        except Exception:
            return self.send_error_json("Invalid JSON payload.", HTTPStatus.BAD_REQUEST)

        app_mode = str(data.get("app_mode", CONFIG.get("app_mode", "office"))).strip().lower()
        if app_mode not in ("home", "office"):
            return self.send_error_json("app_mode must be 'home' or 'office'.", HTTPStatus.BAD_REQUEST)

        domain_label = sanitize_domain_label(str(data.get("local_domain", CONFIG.get("local_domain", "relaydrop"))))
        old_port = int(CONFIG.get("port", 8000))
        try:
            new_port = int(data.get("port", old_port))
        except (TypeError, ValueError):
            return self.send_error_json("Port must be a valid number between 1 and 65535.", HTTPStatus.BAD_REQUEST)
        if not (1 <= new_port <= 65535):
            return self.send_error_json("Port must be between 1 and 65535.", HTTPStatus.BAD_REQUEST)

        env_pub_port = os.environ.get("RELAYDROP_PUBLIC_PORT", "").strip()
        active_port = int(env_pub_port) if (IN_DOCKER and env_pub_port.isdigit()) else old_port
        if IN_DOCKER:
            new_port = active_port
            port_changed = False
        else:
            port_changed = new_port != old_port
        domain_changed = domain_label != sanitize_domain_label(CONFIG.get("local_domain", "relaydrop"))

        CONFIG["app_mode"] = app_mode
        CONFIG["local_domain"] = domain_label
        CONFIG["port"] = new_port
        save_config(CONFIG)
        SETUP_COMPLETED = True

        if domain_changed or MDNS_RESPONDER is None:
            restart_mdns(domain_label)

        append_csv_log(
            "SETUP",
            "-",
            app_mode,
            "Host" if is_host else "Admin",
            f"Mode={app_mode} | Domain={domain_label}.local | Port={new_port}",
            self.client_address[0],
        )

        redirect_url = f"http://localhost:{new_port}" if port_changed else ""
        self.send_json(
            {
                "ok": True,
                "app_mode": app_mode,
                "local_domain": f"{domain_label}.local",
                "port": new_port,
                "restarting": port_changed,
                "redirect_url": redirect_url,
            }
        )
        if port_changed and not IN_DOCKER and SERVER_REF is not None:
            schedule_port_restart(new_port)

    def handle_upload(self):
        try:
            body = self.read_body()
            ct = self.headers.get("Content-Type", "")
            fields, files = parse_multipart(ct, body)
        except OverflowError as exc:
            return self.send_error_json(str(exc), HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        except Exception as exc:
            return self.send_error_json(f"Invalid upload payload: {exc}", HTTPStatus.BAD_REQUEST)

        if not files:
            return self.send_error_json("Please attach at least one file.", HTTPStatus.BAD_REQUEST)

        mode = fields.get("mode", "quick").lower()
        if mode not in ("quick", "office"):
            mode = "quick"

        name = fields.get("name", "").strip()
        employee_id = fields.get("employee_id", "").strip()
        department = fields.get("department", "").strip()
        urgency = fields.get("urgency", "Normal").strip()
        note = fields.get("note", "").strip()
        allowed_network = fields.get("allowed_network", "any").lower()
        if allowed_network not in ("any", "wifi", "lan"):
            allowed_network = "any"

        if mode == "office":
            if not name or not employee_id or not department:
                return self.send_error_json(
                    "Name, Employee ID, and Department are required for Office Handoff.",
                    HTTPStatus.BAD_REQUEST,
                )
            if urgency not in URGENCY_RANK:
                urgency = "Normal"
        else:
            name = name or "Guest"
            urgency = "Normal"

        one_time = fields.get("one_time", "false").lower() in ("true", "1", "yes", "on")
        try:
            expiry_hours = int(fields.get("expiry_hours", str(CONFIG.get("default_expiry_hours", 24))))
        except ValueError:
            expiry_hours = int(CONFIG.get("default_expiry_hours", 24))
        expiry_hours = max(1, min(expiry_hours, 24 * 30))

        now_dt = utc_now()
        expires_dt = now_dt + datetime.timedelta(hours=expiry_hours)

        with STORAGE_LOCK:
            code = generate_code(mode)
            folder = UPLOAD_DIR / code
            folder.mkdir(parents=True, exist_ok=True)

            saved_files = []
            for idx, fobj in enumerate(files, start=1):
                safe_name = sanitize_filename(fobj["filename"])
                stored_name = f"v1_{idx}_{safe_name}"
                (folder / stored_name).write_bytes(fobj["data"])
                saved_files.append(
                    {
                        "stored_name": stored_name,
                        "original_name": fobj["filename"],
                        "size": len(fobj["data"]),
                        "content_type": fobj["content_type"],
                    }
                )

            initial_status = "Pending" if mode == "office" else "Active"
            meta = {
                "code": code,
                "mode": mode,
                "status": initial_status,
                "uploader": {
                    "name": name,
                    "employee_id": employee_id,
                    "department": department,
                },
                "urgency": urgency,
                "note": note,
                "allowed_network": allowed_network,
                "one_time": one_time,
                "expiry_hours": expiry_hours,
                "created_at": now_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "expires_at": expires_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "reviewed_at": "",
                "reviewer_name": "",
                "reviewer_comment": "",
                "download_count": 0,
                "current_version": 1,
                "versions": [
                    {
                        "version": 1,
                        "uploaded_at": now_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "note": note,
                        "files": saved_files,
                    }
                ],
                "history": [
                    {
                        "timestamp": now_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "status": initial_status,
                        "actor": f"{name} ({employee_id})" if employee_id else name,
                        "comment": note or f"Uploaded {len(saved_files)} file(s)",
                    }
                ],
            }
            save_meta(code, meta)

        actor_label = f"{name} ({employee_id})" if employee_id else name
        file_names = ", ".join(f["original_name"] for f in saved_files)
        append_csv_log(
            "UPLOAD",
            code,
            mode,
            actor_label,
            f"v1 ({len(saved_files)} file(s): {file_names}) | Dept={department or '-'} | Urgency={urgency} | Net={allowed_network}",
            self.client_address[0],
        )

        self.send_json({"ok": True, "code": code, "meta": meta}, status=HTTPStatus.CREATED)

    def handle_revise(self, code: str):
        try:
            body = self.read_body()
            ct = self.headers.get("Content-Type", "")
            fields, files = parse_multipart(ct, body)
        except OverflowError as exc:
            return self.send_error_json(str(exc), HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        except Exception as exc:
            return self.send_error_json(f"Invalid upload payload: {exc}", HTTPStatus.BAD_REQUEST)

        if not files:
            return self.send_error_json("Please attach at least one revised file.", HTTPStatus.BAD_REQUEST)

        rev_note = fields.get("note", "").strip()

        with STORAGE_LOCK:
            meta = load_meta(code)
            if not meta:
                return self.send_error_json("Tracking ID not found.", HTTPStatus.NOT_FOUND)
            if meta.get("mode") != "office":
                return self.send_error_json("Revisions are only supported for Office Handoff documents.", HTTPStatus.BAD_REQUEST)
            if is_expired(meta):
                delete_upload_folder(code, "Expired on revision attempt")
                return self.send_error_json("This Tracking ID has expired.", HTTPStatus.GONE)

            new_ver = int(meta.get("current_version", 1)) + 1
            folder = UPLOAD_DIR / code
            saved_files = []
            for idx, fobj in enumerate(files, start=1):
                safe_name = sanitize_filename(fobj["filename"])
                stored_name = f"v{new_ver}_{idx}_{safe_name}"
                (folder / stored_name).write_bytes(fobj["data"])
                saved_files.append(
                    {
                        "stored_name": stored_name,
                        "original_name": fobj["filename"],
                        "size": len(fobj["data"]),
                        "content_type": fobj["content_type"],
                    }
                )

            now_str = iso_now()
            meta["current_version"] = new_ver
            meta["status"] = "Pending"
            meta["versions"].append(
                {
                    "version": new_ver,
                    "uploaded_at": now_str,
                    "note": rev_note,
                    "files": saved_files,
                }
            )
            uploader = meta.get("uploader", {})
            actor_label = f"{uploader.get('name', 'Uploader')} ({uploader.get('employee_id', '')})".strip(" ()")
            meta["history"].append(
                {
                    "timestamp": now_str,
                    "status": "Pending",
                    "actor": actor_label,
                    "comment": rev_note or f"Uploaded revised version v{new_ver}",
                }
            )
            save_meta(code, meta)

        append_csv_log(
            "REVISION",
            code,
            "office",
            actor_label,
            f"Uploaded v{new_ver} ({len(saved_files)} file(s)) | {rev_note}",
            self.client_address[0],
        )
        self.send_json({"ok": True, "meta": meta})

    def handle_track(self, code: str):
        with STORAGE_LOCK:
            meta = load_meta(code)
            if not meta:
                return self.send_error_json("Tracking ID not found or already deleted.", HTTPStatus.NOT_FOUND)
            if is_expired(meta):
                delete_upload_folder(code, "Expired on lookup")
                return self.send_error_json("This Tracking ID has expired and its files were cleaned up.", HTTPStatus.GONE)

        allowed, reason = check_network_allowed(meta.get("allowed_network", "any"), self.client_address[0])
        if not allowed:
            return self.send_error_json(reason, HTTPStatus.FORBIDDEN)

        self.send_json({"ok": True, "meta": meta})

    def handle_download(self, code: str, version_str: str, stored_name: str, inline: bool):
        with STORAGE_LOCK:
            meta = load_meta(code)
            if not meta:
                return self.send_error_json("Tracking ID not found.", HTTPStatus.NOT_FOUND)
            if is_expired(meta):
                delete_upload_folder(code, "Expired on download")
                return self.send_error_json("This Tracking ID has expired.", HTTPStatus.GONE)

            allowed, reason = check_network_allowed(meta.get("allowed_network", "any"), self.client_address[0])
            if not allowed:
                return self.send_error_json(reason, HTTPStatus.FORBIDDEN)

            target_file_info = None
            for ver in meta.get("versions", []):
                if str(ver.get("version")) == version_str:
                    for f in ver.get("files", []):
                        if f.get("stored_name") == stored_name:
                            target_file_info = f
                            break

            if not target_file_info:
                return self.send_error_json("File not found in this upload.", HTTPStatus.NOT_FOUND)

            file_path = (UPLOAD_DIR / code / stored_name).resolve()
            if not str(file_path).startswith(str((UPLOAD_DIR / code).resolve())) or not file_path.is_file():
                return self.send_error_json("File missing on disk.", HTTPStatus.NOT_FOUND)

            file_bytes = file_path.read_bytes()
            meta["download_count"] = int(meta.get("download_count", 0)) + 1
            one_time = bool(meta.get("one_time", False))
            original_name = target_file_info.get("original_name", stored_name)
            mime_type = target_file_info.get("content_type") or mimetypes.guess_type(original_name)[0] or "application/octet-stream"

            if not one_time:
                save_meta(code, meta)

        append_csv_log(
            "PREVIEW" if inline else "DOWNLOAD",
            code,
            meta.get("mode", "quick"),
            self.client_address[0],
            f"v{version_str}: {original_name}",
            self.client_address[0],
        )

        disposition = "inline" if inline else "attachment"
        safe_disp_name = sanitize_filename(original_name)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime_type)
        self.send_header("Content-Disposition", f'{disposition}; filename="{safe_disp_name}"')
        self.send_header("Content-Length", str(len(file_bytes)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(file_bytes)

        if one_time and not inline:
            delete_upload_folder(code, "One-time download completed", self.client_address[0], self.client_address[0])

    def handle_reviewer_auth(self):
        try:
            data = json.loads(self.read_body().decode("utf-8") or "{}")
        except Exception:
            return self.send_error_json("Invalid JSON", HTTPStatus.BAD_REQUEST)
        pin = str(data.get("pin", ""))
        if pin == str(CONFIG.get("reviewer_pin", "1234")):
            return self.send_json({"ok": True})
        return self.send_error_json("Incorrect Reviewer PIN", HTTPStatus.UNAUTHORIZED)

    def handle_reviewer_queue(self, qs: dict):
        if not self.check_reviewer_pin():
            return self.send_error_json("Invalid Reviewer PIN", HTTPStatus.UNAUTHORIZED)

        mode_filter = qs.get("mode", ["office"])[0].lower()
        dept_filter = qs.get("department", [""])[0].strip().lower()
        status_filter = qs.get("status", [""])[0].strip().lower()
        urgency_filter = qs.get("urgency", [""])[0].strip().lower()
        search_q = qs.get("q", [""])[0].strip().lower()

        items = []
        counts = {"Pending": 0, "In Review": 0, "Needs Revision": 0, "Approved": 0, "Active": 0}

        with STORAGE_LOCK:
            if UPLOAD_DIR.exists():
                for entry in UPLOAD_DIR.iterdir():
                    if not entry.is_dir():
                        continue
                    meta = load_meta(entry.name)
                    if not meta:
                        continue
                    if is_expired(meta):
                        delete_upload_folder(entry.name, "Expired during queue refresh")
                        continue

                    if mode_filter != "all" and meta.get("mode") != mode_filter:
                        continue

                    st = meta.get("status", "Pending")
                    if st in counts:
                        counts[st] += 1

                    uploader = meta.get("uploader", {})
                    if dept_filter and uploader.get("department", "").lower() != dept_filter:
                        continue
                    if status_filter and st.lower() != status_filter:
                        continue
                    if urgency_filter and meta.get("urgency", "").lower() != urgency_filter:
                        continue
                    if search_q:
                        haystack = " ".join(
                            [
                                meta.get("code", ""),
                                uploader.get("name", ""),
                                uploader.get("employee_id", ""),
                                uploader.get("department", ""),
                                meta.get("note", ""),
                            ]
                        ).lower()
                        if search_q not in haystack:
                            continue

                    items.append(meta)

        items.sort(key=lambda m: m.get("created_at", ""), reverse=True)
        items.sort(key=lambda m: URGENCY_RANK.get(m.get("urgency", "Normal"), 2), reverse=True)
        items.sort(key=lambda m: 0 if m.get("status") in ("Pending", "In Review") else 1)

        self.send_json({"ok": True, "counts": counts, "items": items})

    def handle_reviewer_decide(self, code: str):
        if not self.check_reviewer_pin():
            return self.send_error_json("Invalid Reviewer PIN", HTTPStatus.UNAUTHORIZED)
        try:
            data = json.loads(self.read_body().decode("utf-8") or "{}")
        except Exception:
            return self.send_error_json("Invalid JSON", HTTPStatus.BAD_REQUEST)

        new_status = data.get("status", "").strip()
        if new_status not in ("In Review", "Approved", "Needs Revision"):
            return self.send_error_json("Invalid status decision.", HTTPStatus.BAD_REQUEST)

        reviewer_name = data.get("reviewer_name", "").strip() or "Reviewer"
        comment = data.get("comment", "").strip()
        if new_status == "Needs Revision" and not comment:
            return self.send_error_json("Please add a short comment explaining what needs revision.", HTTPStatus.BAD_REQUEST)

        with STORAGE_LOCK:
            meta = load_meta(code)
            if not meta:
                return self.send_error_json("Tracking ID not found.", HTTPStatus.NOT_FOUND)
            now_str = iso_now()
            meta["status"] = new_status
            meta["reviewed_at"] = now_str
            meta["reviewer_name"] = reviewer_name
            meta["reviewer_comment"] = comment
            meta["history"].append(
                {
                    "timestamp": now_str,
                    "status": new_status,
                    "actor": reviewer_name,
                    "comment": comment or f"Marked as {new_status}",
                }
            )
            save_meta(code, meta)

        append_csv_log(
            f"REVIEW:{new_status.upper()}",
            code,
            meta.get("mode", "office"),
            reviewer_name,
            comment or new_status,
            self.client_address[0],
        )
        self.send_json({"ok": True, "meta": meta})

    def handle_reviewer_logs(self):
        if not self.check_reviewer_pin():
            return self.send_error_json("Invalid Reviewer PIN", HTTPStatus.UNAUTHORIZED)
        if not LOG_FILE.exists():
            content = b"Timestamp (UTC),Event,Tracking ID,Mode,Actor,Client IP,Details\n"
        else:
            content = LOG_FILE.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", 'attachment; filename="activity_log.csv"')
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def handle_admin_auth(self):
        try:
            data = json.loads(self.read_body().decode("utf-8") or "{}")
        except Exception:
            return self.send_error_json("Invalid JSON", HTTPStatus.BAD_REQUEST)
        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))
        if not check_admin_credentials(username, password):
            return self.send_error_json("Invalid admin username or password.", HTTPStatus.UNAUTHORIZED)
        token = secrets.token_hex(24)
        ADMIN_SESSIONS.add(token)
        cfg = load_admin_config()
        append_csv_log("ADMIN_LOGIN", "-", "admin", username, "Admin console unlocked", self.client_address[0])
        payload = json.dumps(
            {
                "ok": True,
                "token": token,
                "username": cfg.get("admin_username", "admin"),
                "allow_password_change_in_ui": bool(cfg.get("allow_password_change_in_ui", True)),
            }
        ).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Set-Cookie", f"relaydrop_admin={token}; Path=/; SameSite=Lax")
        self.end_headers()
        self.wfile.write(payload)

    def handle_admin_tracks(self, qs: dict):
        if not self.check_admin_token(qs):
            return self.send_error_json("Admin authentication required", HTTPStatus.UNAUTHORIZED)

        mode_filter = qs.get("mode", ["all"])[0].lower()
        status_filter = qs.get("status", [""])[0].strip().lower()
        search_q = qs.get("q", [""])[0].strip().lower()

        items = []
        total_bytes = 0
        counts = {"total": 0, "office": 0, "quick": 0, "pending": 0, "approved": 0, "revision": 0}

        with STORAGE_LOCK:
            if UPLOAD_DIR.exists():
                for entry in UPLOAD_DIR.iterdir():
                    if not entry.is_dir():
                        continue
                    meta = load_meta(entry.name)
                    if not meta:
                        continue
                    if is_expired(meta):
                        delete_upload_folder(entry.name, "Expired during admin refresh")
                        continue

                    folder_bytes = 0
                    for ver in meta.get("versions", []):
                        for f in ver.get("files", []):
                            folder_bytes += int(f.get("size", 0))
                    meta["total_size_bytes"] = folder_bytes
                    total_bytes += folder_bytes

                    counts["total"] += 1
                    if meta.get("mode") == "office":
                        counts["office"] += 1
                    else:
                        counts["quick"] += 1
                    st = meta.get("status", "")
                    if st in ("Pending", "In Review"):
                        counts["pending"] += 1
                    elif st == "Approved":
                        counts["approved"] += 1
                    elif st == "Needs Revision":
                        counts["revision"] += 1

                    if mode_filter != "all" and meta.get("mode") != mode_filter:
                        continue
                    if status_filter and st.lower() != status_filter:
                        continue
                    if search_q:
                        u = meta.get("uploader", {})
                        haystack = " ".join(
                            [
                                meta.get("code", ""),
                                u.get("name", ""),
                                u.get("employee_id", ""),
                                u.get("department", ""),
                                meta.get("note", ""),
                                st,
                            ]
                        ).lower()
                        if search_q not in haystack:
                            continue

                    items.append(meta)

        items.sort(key=lambda m: m.get("created_at", ""), reverse=True)
        return self.send_json({"ok": True, "counts": counts, "total_bytes": total_bytes, "items": items})

    def handle_admin_change_password(self):
        if not self.check_admin_token():
            return self.send_error_json("Admin authentication required", HTTPStatus.UNAUTHORIZED)
        cfg = load_admin_config()
        if not cfg.get("allow_password_change_in_ui", True):
            return self.send_error_json(
                "Password changes via UI are disabled in adminconfig.json.", HTTPStatus.FORBIDDEN
            )
        try:
            data = json.loads(self.read_body().decode("utf-8") or "{}")
        except Exception:
            return self.send_error_json("Invalid JSON", HTTPStatus.BAD_REQUEST)

        current_pw = str(data.get("current_password", ""))
        new_pw = str(data.get("new_password", ""))
        new_username = str(data.get("new_username", "")).strip()

        cur_user = str(cfg.get("admin_username", "admin"))
        if not check_admin_credentials(cur_user, current_pw):
            return self.send_error_json("Current admin password is incorrect.", HTTPStatus.UNAUTHORIZED)
        if len(new_pw) < 4:
            return self.send_error_json("New password must be at least 4 characters long.", HTTPStatus.BAD_REQUEST)

        if new_username:
            cfg["admin_username"] = new_username
        cfg.pop("admin_password", None)
        cfg["admin_password_hash"] = hash_password(new_pw)
        save_admin_config(cfg)

        append_csv_log(
            "ADMIN_PASSWORD_CHANGED",
            "-",
            "admin",
            cfg["admin_username"],
            "Updated credentials in adminconfig.json",
            self.client_address[0],
        )
        return self.send_json({"ok": True, "username": cfg["admin_username"]})

    def handle_admin_logs(self):
        if not self.check_admin_token():
            return self.send_error_json("Admin authentication required", HTTPStatus.UNAUTHORIZED)
        if not LOG_FILE.exists():
            content = b"Timestamp (UTC),Event,Tracking ID,Mode,Actor,Client IP,Details\n"
        else:
            content = LOG_FILE.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", 'attachment; filename="activity_log.csv"')
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def print_startup_banner(port: int):
    hostname = socket.gethostname()
    interfaces = detect_network_interfaces()
    domain_url = f"http://{ACTIVE_MDNS_DOMAIN}:{port}" if port != 80 else f"http://{ACTIVE_MDNS_DOMAIN}"
    print("")
    print("=" * 66)
    print("  RelayDrop  |  Zero-Dependency File Share & Approval Tracker")
    print("=" * 66)
    print(f"  Upload Folder : {UPLOAD_DIR}")
    print(f"  Activity Log  : {LOG_FILE}")
    print(f"  Reviewer PIN  : {CONFIG.get('reviewer_pin', '1234')}  (change in config.json)")
    print(f"  Admin Config  : {ADMIN_CONFIG_PATH}  (default: admin / admin123)")
    print("-" * 66)
    print("  Custom Local Domain (mDNS):")
    status_note = "ACTIVE" if MDNS_ACTIVE else "Unavailable (use IP links below)"
    print(f"    {domain_url}  [{status_note}]")
    print("")
    print("  Direct Links (Same Wi-Fi or Wired LAN):")
    print(f"    [This PC  ] http://localhost:{port}")
    print(f"    [PC Name  ] http://{hostname}:{port}")
    for iface in interfaces:
        tag = "Wi-Fi" if iface["kind"] == "wifi" else "Wired LAN"
        print(f"    [{tag:9}] http://{iface['ip']}:{port}  ({iface['name']})")
    print("-" * 66)
    print("  Press Ctrl+C to stop. All uploaded files & logs stay saved on disk.")
    print("=" * 66)


def main():
    global SETUP_COMPLETED, SERVER_REF

    parser = argparse.ArgumentParser(description="RelayDrop Server v2")
    parser.add_argument("--skip-setup", action="store_true", help="Skip the browser startup wizard and use saved config.json")
    parser.add_argument("--no-prompt", action="store_true", help="Alias for --skip-setup")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the web browser")
    parser.add_argument("--domain", type=str, default="", help="Override local domain name (without .local)")
    parser.add_argument("--mode", type=str, default="", help="Override mode ('home' or 'office')")
    parser.add_argument("--port", type=int, default=0, help="Override listening port")
    args = parser.parse_args()

    if args.port > 0:
        CONFIG["port"] = args.port
    if args.domain:
        CONFIG["local_domain"] = sanitize_domain_label(args.domain)
    if args.mode in ("home", "office"):
        CONFIG["app_mode"] = args.mode
    if args.skip_setup or args.no_prompt:
        SETUP_COMPLETED = True

    chosen_label = sanitize_domain_label(CONFIG.get("local_domain", "relaydrop"))
    host = CONFIG.get("host", "0.0.0.0")
    port = int(CONFIG.get("port", 8000))

    restart_mdns(chosen_label)
    run_cleanup_once()
    t = threading.Thread(target=cleanup_worker, daemon=True)
    t.start()

    global PENDING_REBIND_PORT
    first_launch = True
    try:
        while True:
            PENDING_REBIND_PORT = None
            server = QuietThreadingHTTPServer((host, port), RelayDropHandler)
            SERVER_REF = server
            print_startup_banner(port)

            if first_launch and not args.no_browser:
                first_launch = False
                open_url = f"http://localhost:{port}"
                threading.Timer(0.6, lambda: webbrowser.open(open_url)).start()

            server.serve_forever()
            server.server_close()
            SERVER_REF = None

            if PENDING_REBIND_PORT is not None:
                port = PENDING_REBIND_PORT
                CONFIG["port"] = port
                print(f"\n[INFO] Rebinding RelayDrop cleanly to port {port}...")
                continue
            break
    except KeyboardInterrupt:
        print("\n[INFO] Shutting down RelayDrop cleanly...")
        if MDNS_RESPONDER is not None:
            MDNS_RESPONDER.stop()
        if SERVER_REF is not None:
            SERVER_REF.server_close()


if __name__ == "__main__":
    main()