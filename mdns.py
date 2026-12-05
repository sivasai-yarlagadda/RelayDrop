#!/usr/bin/env python3
"""
Pure-Python Zero-Dependency mDNS Responder (RFC 6762 subset).
Answers IPv4 A-record queries for <name>.local on UDP multicast 224.0.0.251:5353
using only Python's standard library (socket, struct, threading).
"""

import socket
import struct
import threading

MDNS_ADDR = "224.0.0.251"
MDNS_PORT = 5353
TYPE_A = 1
TYPE_ANY = 255
CLASS_IN = 1


def encode_dns_name(hostname: str) -> bytes:
    parts = [p.encode("utf-8") for p in hostname.strip(".").split(".") if p]
    out = b"".join(bytes([len(p)]) + p for p in parts)
    return out + b"\x00"


def decode_dns_name(packet: bytes, offset: int):
    labels = []
    jumped = False
    orig_offset = offset
    max_hops = 20
    hops = 0

    while offset < len(packet) and hops < max_hops:
        length = packet[offset]
        if length == 0:
            offset += 1
            break
        if (length & 0xC0) == 0xC0:
            if offset + 1 >= len(packet):
                break
            pointer = ((length & 0x3F) << 8) | packet[offset + 1]
            if not jumped:
                orig_offset = offset + 2
                jumped = True
            offset = pointer
            hops += 1
        else:
            offset += 1
            if offset + length > len(packet):
                break
            labels.append(packet[offset : offset + length].decode("utf-8", errors="ignore"))
            offset += length

    next_offset = orig_offset if jumped else offset
    return ".".join(labels).lower(), next_offset


def parse_mdns_queries(packet: bytes):
    """Returns list of (qname_lower, qtype) from a raw DNS/mDNS packet."""
    if len(packet) < 12:
        return []
    flags, qdcount = struct.unpack("!HH", packet[2:6])
    # Ignore responses (QR bit set)
    if flags & 0x8000:
        return []
    offset = 12
    queries = []
    for _ in range(qdcount):
        qname, offset = decode_dns_name(packet, offset)
        if offset + 4 > len(packet):
            break
        qtype, _qclass = struct.unpack("!HH", packet[offset : offset + 4])
        offset += 4
        queries.append((qname, qtype))
    return queries


def build_mdns_a_response(hostname: str, ip_addresses: list, ttl: int = 120) -> bytes:
    """Builds an authoritative mDNS response packet containing A records for ip_addresses."""
    valid_ips = []
    for ip in ip_addresses:
        try:
            valid_ips.append(socket.inet_aton(ip))
        except OSError:
            continue
    if not valid_ips:
        return b""

    # Header: ID=0, Flags=0x8400 (Response + Authoritative), QD=0, AN=len(valid_ips), NS=0, AR=0
    header = struct.pack("!HHHHHH", 0, 0x8400, 0, len(valid_ips), 0, 0)
    encoded_name = encode_dns_name(hostname)
    answers = []
    for packed_ip in valid_ips:
        # Cache-flush bit (0x8000) | CLASS_IN (1)
        rr = encoded_name + struct.pack("!HHIH", TYPE_A, 0x8000 | CLASS_IN, ttl, 4) + packed_ip
        answers.append(rr)
    return header + b"".join(answers)


class MDNSResponder:
    def __init__(self, domain_label: str, ip_provider):
        clean_label = "".join(c for c in domain_label.lower() if c.isalnum() or c == "-").strip("-")
        if not clean_label:
            clean_label = "relaydrop"
        self.hostname = f"{clean_label}.local"
        self.ip_provider = ip_provider
        self._stop_event = threading.Event()
        self._thread = None
        self._sock = None
        self.active = False

    def start(self) -> bool:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if hasattr(socket, "SO_REUSEPORT"):
                try:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                except OSError:
                    pass
            sock.bind(("", MDNS_PORT))
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
            try:
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 1)
            except OSError:
                pass
            joined = False
            for ip in (self.ip_provider() or []):
                try:
                    mreq = struct.pack("4s4s", socket.inet_aton(MDNS_ADDR), socket.inet_aton(ip))
                    sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
                    joined = True
                except OSError:
                    pass
            if not joined:
                mreq = struct.pack("4s4s", socket.inet_aton(MDNS_ADDR), socket.inet_aton("0.0.0.0"))
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
            sock.settimeout(1.0)
            self._sock = sock
            self.active = True
        except OSError:
            self.active = False
            return False

        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return True

    def _run(self):
        # Send one unsolicited announcement on startup
        self._announce()
        while not self._stop_event.is_set():
            try:
                data, _addr = self._sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                break

            try:
                queries = parse_mdns_queries(data)
                for qname, qtype in queries:
                    if qname == self.hostname and qtype in (TYPE_A, TYPE_ANY):
                        self._announce()
                        break
            except Exception:
                continue

    def _announce(self):
        if not self._sock:
            return
        ips = self.ip_provider()
        packet = build_mdns_a_response(self.hostname, ips)
        if packet:
            try:
                self._sock.sendto(packet, (MDNS_ADDR, MDNS_PORT))
            except OSError:
                pass

    def stop(self):
        self._stop_event.set()
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
        self.active = False
