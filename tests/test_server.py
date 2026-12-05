#!/usr/bin/env python3
"""
Automated end-to-end tests for RelayDrop (100% Python Standard Library unittest).
Run via: python -m unittest discover -s tests -v
"""

import json
import os
import shutil
import socket
import struct
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import mdns
import server


def build_multipart(fields: dict, files: list):
    boundary = "----RelayDropTestBoundary7MA4YWxkTrZu0gW"
    lines = []
    for k, v in fields.items():
        lines.append(f"--{boundary}\r\n".encode())
        lines.append(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode())
        lines.append(f"{v}\r\n".encode())
    for field_name, filename, content_type, data in files:
        lines.append(f"--{boundary}\r\n".encode())
        lines.append(
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode()
        )
        lines.append(f"Content-Type: {content_type}\r\n\r\n".encode())
        lines.append(data + b"\r\n")
    lines.append(f"--{boundary}--\r\n".encode())
    body = b"".join(lines)
    return f"multipart/form-data; boundary={boundary}", body


class TestMDNS(unittest.TestCase):
    def test_encode_decode_and_response(self):
        qname = mdns.encode_dns_name("teamshare.local")
        # Build a standard mDNS query packet for teamshare.local A record
        query_pkt = struct.pack("!HHHHHH", 0, 0, 1, 0, 0, 0) + qname + struct.pack("!HH", mdns.TYPE_A, mdns.CLASS_IN)
        parsed = mdns.parse_mdns_queries(query_pkt)
        self.assertEqual(parsed, [("teamshare.local", mdns.TYPE_A)])

        resp = mdns.build_mdns_a_response("teamshare.local", ["192.168.1.42"])
        self.assertTrue(len(resp) > 20)
        self.assertIn(socket.inet_aton("192.168.1.42"), resp)


class TestRelayDropEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = Path(tempfile.mkdtemp(prefix="relaydrop_test_"))
        cls.orig_upload_dir = server.UPLOAD_DIR
        cls.orig_log_file = server.LOG_FILE
        cls.orig_admin_cfg = server.ADMIN_CONFIG_PATH
        cls.orig_config_path = server.CONFIG_PATH
        server.UPLOAD_DIR = cls.tmp_dir / "uploads"
        server.LOG_FILE = cls.tmp_dir / "activity_log.csv"
        server.ADMIN_CONFIG_PATH = cls.tmp_dir / "adminconfig.json"
        server.CONFIG_PATH = cls.tmp_dir / "config.json"
        server.save_admin_config({"admin_username": "admin", "admin_password": "admin123", "allow_password_change_in_ui": True})
        server.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        server.CONFIG["reviewer_pin"] = "9876"

        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.RelayDropHandler)
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        server.UPLOAD_DIR = cls.orig_upload_dir
        server.LOG_FILE = cls.orig_log_file
        server.ADMIN_CONFIG_PATH = cls.orig_admin_cfg
        server.CONFIG_PATH = cls.orig_config_path
        shutil.rmtree(cls.tmp_dir, ignore_errors=True)

    def _req(self, method, path, body=None, headers=None):
        req = urllib.request.Request(self.base_url + path, data=body, method=method)
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, resp.read(), resp.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def test_01_quick_share_one_time_download(self):
        ct, body = build_multipart(
            {"mode": "quick", "name": "Home PC", "one_time": "true", "expiry_hours": "24"},
            [("files", "hello.txt", "text/plain", b"Hello from home LAN!")],
        )
        status, raw, _ = self._req("POST", "/api/upload", body, {"Content-Type": ct})
        self.assertEqual(status, 201)
        data = json.loads(raw)
        code = data["code"]
        self.assertTrue(code.startswith("QCK-"))

        # Track lookup succeeds
        status, raw, _ = self._req("GET", f"/api/track/{code}")
        self.assertEqual(status, 200)
        meta = json.loads(raw)["meta"]
        stored_name = meta["versions"][0]["files"][0]["stored_name"]

        # First download returns exact bytes
        status, dl_bytes, _ = self._req("GET", f"/api/download/{code}/1/{stored_name}")
        self.assertEqual(status, 200)
        self.assertEqual(dl_bytes, b"Hello from home LAN!")

        # Second lookup returns 404 because one_time deleted it
        status, _, _ = self._req("GET", f"/api/track/{code}")
        self.assertEqual(status, 404)

    def test_02_office_handoff_revision_and_approval_flow(self):
        # 1. Submit v1
        ct, body = build_multipart(
            {
                "mode": "office",
                "name": "Aarav Kumar",
                "employee_id": "EMP-108",
                "department": "Finance",
                "urgency": "Urgent",
                "note": "Q4 Budget Sheet",
            },
            [("files", "budget_v1.txt", "text/plain", b"Budget Draft V1")],
        )
        status, raw, _ = self._req("POST", "/api/upload", body, {"Content-Type": ct})
        self.assertEqual(status, 201)
        code = json.loads(raw)["code"]
        self.assertTrue(code.startswith("DOC-"))

        # 2. Reviewer PIN check (wrong vs right)
        status, _, _ = self._req("POST", "/api/reviewer/auth", json.dumps({"pin": "0000"}).encode())
        self.assertEqual(status, 401)
        status, _, _ = self._req("POST", "/api/reviewer/auth", json.dumps({"pin": "9876"}).encode())
        self.assertEqual(status, 200)

        # 3. Reviewer Queue lists the document
        status, raw, _ = self._req(
            "GET", "/api/reviewer/queue?mode=office&urgency=Urgent", headers={"X-Reviewer-Pin": "9876"}
        )
        self.assertEqual(status, 200)
        qdata = json.loads(raw)
        self.assertEqual(len(qdata["items"]), 1)
        self.assertEqual(qdata["items"][0]["code"], code)

        # 4. Reviewer requests revision
        decision = json.dumps(
            {"status": "Needs Revision", "reviewer_name": "Meera", "comment": "Update tax totals"}
        ).encode()
        status, raw, _ = self._req(
            "POST",
            f"/api/reviewer/decide/{code}",
            decision,
            {"Content-Type": "application/json", "X-Reviewer-Pin": "9876"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["meta"]["status"], "Needs Revision")

        # 5. Uploader submits v2 revision
        ct2, body2 = build_multipart(
            {"note": "Fixed tax totals"},
            [("files", "budget_v2.txt", "text/plain", b"Budget Final V2")],
        )
        status, raw, _ = self._req("POST", f"/api/revise/{code}", body2, {"Content-Type": ct2})
        self.assertEqual(status, 200)
        meta_v2 = json.loads(raw)["meta"]
        self.assertEqual(meta_v2["current_version"], 2)
        self.assertEqual(meta_v2["status"], "Pending")

        # 6. Reviewer approves v2
        approve = json.dumps(
            {"status": "Approved", "reviewer_name": "Meera", "comment": "Looks great!"}
        ).encode()
        status, raw, _ = self._req(
            "POST",
            f"/api/reviewer/decide/{code}",
            approve,
            {"Content-Type": "application/json", "X-Reviewer-Pin": "9876"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["meta"]["status"], "Approved")

        # 7. CSV audit log contains all events
        status, csv_raw, _ = self._req("GET", "/api/reviewer/logs", headers={"X-Reviewer-Pin": "9876"})
        self.assertEqual(status, 200)
        csv_text = csv_raw.decode("utf-8")
        self.assertIn("UPLOAD", csv_text)
        self.assertIn("REVISION", csv_text)
        self.assertIn("REVIEW:APPROVED", csv_text)



    def test_03_admin_tracks_and_password_change(self):
        # 1. Admin login with wrong password fails
        status, _, _ = self._req(
            "POST",
            "/api/admin/auth",
            json.dumps({"username": "admin", "password": "wrong"}).encode(),
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 401)

        # 2. Admin login with default credentials succeeds
        status, raw, _ = self._req(
            "POST",
            "/api/admin/auth",
            json.dumps({"username": "admin", "password": "admin123"}).encode(),
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        token = json.loads(raw)["token"]

        # 3. Admin tracks lists all active tracks and disk usage
        status, raw, _ = self._req("GET", "/api/admin/tracks?mode=all", headers={"X-Admin-Token": token})
        self.assertEqual(status, 200)
        tdata = json.loads(raw)
        self.assertGreaterEqual(tdata["counts"]["total"], 1)
        self.assertGreater(tdata["total_bytes"], 0)

        # 4. Admin changes password (persisted hashed in adminconfig.json)
        status, raw, _ = self._req(
            "POST",
            "/api/admin/change-password",
            json.dumps({"new_username": "admin", "current_password": "admin123", "new_password": "NewSecret99!"}).encode(),
            {"Content-Type": "application/json", "X-Admin-Token": token},
        )
        self.assertEqual(status, 200)

        # 5. Old password now fails, new password succeeds
        status, _, _ = self._req(
            "POST",
            "/api/admin/auth",
            json.dumps({"username": "admin", "password": "admin123"}).encode(),
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 401)
        status, _, _ = self._req(
            "POST",
            "/api/admin/auth",
            json.dumps({"username": "admin", "password": "NewSecret99!"}).encode(),
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)



    def test_04_ipconfig_filters_virtual_adapters(self):
        sample = """
Windows IP Configuration

Ethernet adapter VMware Network Adapter VMnet1:
   IPv4 Address. . . . . . . . . . . : 192.168.111.100
   Default Gateway . . . . . . . . . :

Ethernet adapter vEthernet (WSL):
   IPv4 Address. . . . . . . . . . . : 172.24.16.1
   Default Gateway . . . . . . . . . :

Wireless LAN adapter Wi-Fi:
   IPv4 Address. . . . . . . . . . . : 192.168.0.109
   Default Gateway . . . . . . . . . : 192.168.0.1

Ethernet adapter Ethernet:
   IPv4 Address. . . . . . . . . . . : 192.168.111.100
   IPv4 Address. . . . . . . . . . . : 192.168.150.200
   Default Gateway . . . . . . . . . :
"""
        ifaces = server.parse_windows_ipconfig(sample)
        ips = [i["ip"] for i in ifaces]
        self.assertEqual(ips, ["192.168.0.109", "192.168.111.100", "192.168.150.200"])



    def test_05_ui_setup_home_and_office_modes(self):
        # Switch to Home mode + custom local domain from host (127.0.0.1)
        payload = json.dumps({"app_mode": "home", "local_domain": "myhome", "port": server.CONFIG["port"]}).encode()
        status, raw, _ = self._req("POST", "/api/setup", payload, {"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        data = json.loads(raw)
        self.assertEqual(data["app_mode"], "home")
        self.assertEqual(data["local_domain"], "myhome.local")

        # /api/info reflects Home mode and setup_required=False
        status, raw, _ = self._req("GET", "/api/info")
        self.assertEqual(status, 200)
        info = json.loads(raw)
        self.assertEqual(info["app_mode"], "home")
        self.assertFalse(info["setup_required"])

        # Switching mode after initial setup WITHOUT Admin token must fail (401)
        payload2 = json.dumps({"app_mode": "office", "local_domain": "relaydrop", "port": server.CONFIG["port"]}).encode()
        status, _, _ = self._req("POST", "/api/setup", payload2, {"Content-Type": "application/json"})
        self.assertEqual(status, 401)

        # Sign in as Admin and switch back to Office mode (200)
        status, raw, _ = self._req(
            "POST",
            "/api/admin/auth",
            json.dumps({"username": "admin", "password": "NewSecret99!"}).encode(),
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        admin_token = json.loads(raw)["token"]
        status, raw, _ = self._req(
            "POST",
            "/api/setup",
            payload2,
            {"Content-Type": "application/json", "X-Admin-Token": admin_token},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["app_mode"], "office")


if __name__ == "__main__":
    unittest.main()
