#!/usr/bin/env python3
"""
Real-connection DNS, IPv4/IPv6 egress, and AI endpoint leak verification script.
Rule inclusion != leak prevention. Run this BEFORE and AFTER enabling your proxy client
to verify real DNS resolution, IPv4/IPv6 egress consistency, and AI endpoint reachability.
"""

from __future__ import annotations

import json
import socket
import ssl
import sys
import urllib.request
from typing import Dict, List, Tuple

AI_ENDPOINTS: List[Tuple[str, str]] = [
    ("ChatGPT", "chatgpt.com"),
    ("OpenAI API / Codex", "api.openai.com"),
    ("Claude", "claude.ai"),
    ("Anthropic API", "api.anthropic.com"),
    ("Gemini Web", "gemini.google.com"),
    ("Gemini API", "generativelanguage.googleapis.com"),
    ("Antigravity API", "antigravity-pa.googleapis.com"),
    ("Google Account", "accounts.google.com"),
    ("Muse", "muse.ai"),
    ("Grok", "grok.com"),
    ("xAI API", "api.x.ai"),
    ("Cursor API", "api2.cursor.sh"),
    ("Manus Web", "manus.im"),
    ("Manus API", "api.manus.ai"),
    ("OpenRouter", "openrouter.ai"),
    ("Cloudflare Turnstile", "challenges.cloudflare.com"),
]


def fetch_trace(host: str, family: int) -> Dict[str, str]:
    """Force IPv4 or IPv6 HTTPS connection to Cloudflare trace to observe actual egress IP & colo/loc."""
    infos = socket.getaddrinfo(host, 443, family, socket.SOCK_STREAM)
    if not infos:
        return {"error": "no address"}
    af, socktype, proto, _, sa = infos[0]
    ctx = ssl.create_default_context()
    with socket.socket(af, socktype, proto) as raw_sock:
        raw_sock.settimeout(6)
        raw_sock.connect(sa)
        with ctx.wrap_socket(raw_sock, server_hostname=host) as tls_sock:
            req = f"GET /cdn-cgi/trace HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n"
            tls_sock.sendall(req.encode("ascii"))
            chunks = []
            while True:
                buf = tls_sock.recv(4096)
                if not buf:
                    break
                chunks.append(buf)
    body = b"".join(chunks).decode("utf-8", errors="replace").split("\r\n\r\n", 1)[-1]
    result = {}
    for line in body.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            result[k.strip()] = v.strip()
    result["_peer_ip"] = sa[0]
    return result


def probe_dns_and_tls(host: str) -> Dict[str, object]:
    v4: List[str] = []
    v6: List[str] = []
    try:
        for res in socket.getaddrinfo(host, 443, socket.AF_INET, socket.SOCK_STREAM):
            ip = res[4][0]
            if ip not in v4:
                v4.append(ip)
    except OSError:
        pass
    try:
        for res in socket.getaddrinfo(host, 443, socket.AF_INET6, socket.SOCK_STREAM):
            ip = res[4][0]
            if ip not in v6:
                v6.append(ip)
    except OSError:
        pass

    tls_status = "UNREACHABLE"
    peer_ip = "-"
    if v4 or v6:
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((host, 443), timeout=5) as sock:
                peer_ip = sock.getpeername()[0]
                with ctx.wrap_socket(sock, server_hostname=host) as tls:
                    tls_status = f"OK ({tls.version()})"
        except Exception as exc:
            tls_status = f"ERR ({type(exc).__name__}: {exc})"

    return {"v4": v4, "v6": v6, "peer_ip": peer_ip, "tls": tls_status}


def main() -> int:
    print("=== 1. Egress IP & Region Probe (Cloudflare Trace) ===")
    for label, fam in [("IPv4", socket.AF_INET), ("IPv6", socket.AF_INET6)]:
        try:
            t = fetch_trace("cloudflare.com", fam)
            print(
                f"  {label}: ip={t.get('ip', '?')} loc={t.get('loc', '?')} "
                f"colo={t.get('colo', '?')} warp={t.get('warp', '?')} peer={t.get('_peer_ip', '?')}"
            )
        except Exception as exc:
            print(f"  {label}: unavailable ({type(exc).__name__}: {exc})")

    print("\n=== 2. Real DNS (A / AAAA) & TLS Connection Probe for Major AI Endpoints ===")
    print(f"{'Service':<22} {'Host':<36} {'A (IPv4)':<18} {'AAAA':<14} {'TLS Result'}")
    print("-" * 116)
    fakeip_detected = 0
    real_ipv6_resolved = 0
    mapped_v6_resolved = 0
    for svc, host in AI_ENDPOINTS:
        r = probe_dns_and_tls(host)
        v4_first = r["v4"][0] if r["v4"] else "-"
        v6_list: List[str] = r["v6"]
        real_v6 = [ip for ip in v6_list if not ip.startswith("::ffff:") and not ip.startswith("fc") and not ip.startswith("fd")]
        if real_v6:
            v6_tag = f"REAL({real_v6[0][:14]})"
            real_ipv6_resolved += 1
        elif v6_list:
            v6_tag = "mapped/fake"
            mapped_v6_resolved += 1
        else:
            v6_tag = "no"
        if v4_first.startswith("198.18.") or v4_first.startswith("198.19."):
            fakeip_detected += 1
        print(f"{svc:<22} {host:<36} {v4_first:<18} {v6_tag:<14} {r['tls']} [peer={r['peer_ip']}]")

    print("\n=== 3. Leak Risk Summary ===")
    print(f"  Synthetic/FakeIP (198.18.0.0/15) detected : {fakeip_detected}/{len(AI_ENDPOINTS)}")
    print(f"  Mapped/Fake IPv6 (::ffff: / ULA)          : {mapped_v6_resolved}/{len(AI_ENDPOINTS)}")
    print(f"  Real global IPv6 (AAAA) records           : {real_ipv6_resolved}/{len(AI_ENDPOINTS)}")
    if fakeip_detected == 0:
        print("  [WARN] No FakeIP/Synthetic addressing observed: traffic is using real system DNS or non-TUN proxy.")
    if real_ipv6_resolved > 0:
        print("  [WARN] Real global AAAA records resolved: on dual-stack hosts with IPv4-only TUN (such as Anywhere), IPv6 traffic may bypass the tunnel and leak your real ISP IPv6!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
