"""Shared zero-dependency HTTP/SSRF safety helpers for agent skills.

Canonical source: scripts/shared/_net_safety.py (synced into skills via
`node scripts/sync-shared.mjs`). Python 3 stdlib only.

Prevents four recurring failure modes across URL-fetching skills:
1. Direct SSRF to private, loopback, link-local, site-local, metadata, or NAT64 IPs.
2. Redirect-hop SSRF (validating redirects AFTER urllib already fetched them).
3. DNS-rebinding TOCTOU (resolving once to check and a second time to connect).
4. Cross-origin credential leaks (`Authorization` / `Cookie` sent after redirect).
"""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
import urllib.parse
from typing import Any

SENSITIVE_HEADERS = frozenset({"authorization", "cookie", "proxy-authorization"})
NAT64_WELL_KNOWN = ipaddress.IPv6Network("64:ff9b::/96")
NAT64_LOCAL = ipaddress.IPv6Network("64:ff9b:1::/48")


def _is_public_ip(ip_str: str) -> bool:
    """Return True only if ip_str is a globally routable unicast address."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False

    if isinstance(ip, ipaddress.IPv6Address):
        if ip.scope_id is not None or ip.is_site_local:
            return False
        if ip.ipv4_mapped is not None:
            return _is_public_ip(str(ip.ipv4_mapped))
        if ip in NAT64_WELL_KNOWN or ip in NAT64_LOCAL:
            return False
        if ip.sixtofour is not None and not _is_public_ip(str(ip.sixtofour)):
            return False
        if ip.teredo is not None:
            return False

    return (
        ip.is_global
        and not ip.is_private
        and not ip.is_loopback
        and not ip.is_link_local
        and not ip.is_multicast
        and not ip.is_reserved
        and not ip.is_unspecified
    )


def _parse_literal_ip(host: str) -> str | None:
    """Parse standard IPv4/IPv6 or legacy decimal/hex/octal/shorthand IPv4 literals."""
    try:
        ipaddress.ip_address(host)
        return host
    except ValueError:
        pass
    # Catch non-standard IPv4 notations (2130706433, 0x7f000001, 127.1, 0177.0.0.1)
    try:
        packed = socket.inet_aton(host)
        return socket.inet_ntoa(packed)
    except OSError:
        return None


def validate_public_http_url(url: str, *, resolve_dns: bool = True) -> tuple[urllib.parse.SplitResult, list[str]]:
    """Validate URL scheme/host/port and optionally resolve + verify all A/AAAA records are public IPs.

    Returns `(split_url, validated_ips)` or raises `ValueError`.
    """
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Disallowed URL scheme: {parsed.scheme!r}")
    host = parsed.hostname
    if not host:
        raise ValueError("URL is missing a hostname")
    if parsed.port is not None and parsed.port <= 0:
        raise ValueError(f"Disallowed port: {parsed.port}")

    norm_host = host.lower().rstrip(".")
    if (
        norm_host in {"localhost", "localhost.localdomain"}
        or norm_host.endswith(".localhost")
        or norm_host.endswith(".local")
    ):
        raise ValueError(f"Disallowed local hostname: {host!r}")

    literal_ip = _parse_literal_ip(host)
    if literal_ip is not None:
        if not _is_public_ip(literal_ip):
            raise ValueError(f"Disallowed non-public IP address: {host}")
        return parsed, [literal_ip]

    if not resolve_dns:
        return parsed, []

    port = (443 if parsed.scheme == "https" else 80) if parsed.port is None else parsed.port
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError(f"DNS resolution failed for {host!r}: {exc}") from exc

    ips: list[str] = []
    for _fam, _type, _proto, _canon, sockaddr in infos:
        ip_str = str(sockaddr[0])
        if not _is_public_ip(ip_str):
            raise ValueError(f"Hostname {host!r} resolved to non-public IP {ip_str}")
        if ip_str not in ips:
            ips.append(ip_str)
    if not ips:
        raise ValueError(f"No IP addresses resolved for {host!r}")
    return parsed, ips


def _origin_key(parsed: urllib.parse.SplitResult) -> tuple[str, str, int]:
    port = (443 if parsed.scheme == "https" else 80) if parsed.port is None else parsed.port
    return (parsed.scheme.lower(), (parsed.hostname or "").lower(), port)


def strip_cross_origin_headers(
    headers: dict[str, str],
    from_url: str,
    to_url: str,
) -> dict[str, str]:
    """Strip Authorization/Cookie/Proxy-Authorization when navigating across origins."""
    orig_a = _origin_key(urllib.parse.urlsplit(from_url))
    orig_b = _origin_key(urllib.parse.urlsplit(to_url))
    if orig_a == orig_b:
        return dict(headers)
    return {k: v for k, v in headers.items() if k.lower() not in SENSITIVE_HEADERS}


class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host: str, pinned_ip: str, port: int | None = None, timeout: float = 10.0) -> None:
        super().__init__(host, port=port, timeout=timeout)
        self._pinned_ip = pinned_ip

    def connect(self) -> None:
        self.sock = socket.create_connection((self._pinned_ip, self.port), self.timeout, self.source_address)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(
        self,
        host: str,
        pinned_ip: str,
        port: int | None = None,
        timeout: float = 10.0,
        context: ssl.SSLContext | None = None,
    ) -> None:
        super().__init__(host, port=port, timeout=timeout, context=context)
        self._pinned_ip = pinned_ip

    def connect(self) -> None:
        raw_sock = socket.create_connection((self._pinned_ip, self.port), self.timeout, self.source_address)
        try:
            self.sock = self._context.wrap_socket(raw_sock, server_hostname=self.host)
        except Exception:
            raw_sock.close()
            raise


def _open_pinned_connection(
    scheme: str,
    host: str,
    port: int,
    ips: list[str],
    timeout: float,
    ssl_ctx: ssl.SSLContext,
) -> http.client.HTTPConnection:
    """Connect to the first reachable validated IP (handles IPv4-only hosts with dual-stack DNS)."""
    last_err: OSError | None = None
    for ip in ips:
        conn: http.client.HTTPConnection
        if scheme == "https":
            conn = _PinnedHTTPSConnection(host, ip, port=port, timeout=timeout, context=ssl_ctx)
        else:
            conn = _PinnedHTTPConnection(host, ip, port=port, timeout=timeout)
        try:
            conn.connect()
            return conn
        except OSError as exc:
            conn.close()
            last_err = exc
    assert last_err is not None
    raise last_err


def safe_fetch(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 10.0,
    max_bytes: int = 5_000_000,
    max_redirects: int = 5,
    method: str = "GET",
) -> dict[str, Any]:
    """Fetch a public HTTP/HTTPS URL with DNS-pinned sockets, hop-by-hop SSRF validation, and header stripping."""
    cur_url = url
    cur_headers = dict(headers or {})
    chain: list[dict[str, Any]] = []
    ssl_ctx = ssl.create_default_context()

    cur_method = method.upper()
    for _hop in range(max_redirects + 1):
        parsed, ips = validate_public_http_url(cur_url, resolve_dns=True)
        host = parsed.hostname or ""
        port = (443 if parsed.scheme == "https" else 80) if parsed.port is None else parsed.port
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"

        req_headers = dict(cur_headers)
        if not any(k.lower() == "user-agent" for k in req_headers):
            req_headers["User-Agent"] = "skills-safe-fetch/1.0"

        conn = _open_pinned_connection(parsed.scheme, host, port, ips, timeout, ssl_ctx)
        try:
            conn.request(cur_method, path, headers=req_headers)
            resp = conn.getresponse()
            status = resp.status
            raw_headers = resp.getheaders()
            loc = resp.getheader("Location")
            if status in (301, 302, 303, 307, 308) and loc:
                next_url = urllib.parse.urljoin(cur_url, loc)
                chain.append({"url": cur_url, "status": status, "location": next_url})
                cur_headers = strip_cross_origin_headers(cur_headers, cur_url, next_url)
                if status == 303 and cur_method not in ("GET", "HEAD"):
                    cur_method = "GET"
                cur_url = next_url
                continue

            body = resp.read(max_bytes + 1)
            truncated = len(body) > max_bytes
            if truncated:
                body = body[:max_bytes]
            # Preserve all duplicate response headers (e.g., multiple X-Robots-Tag values)
            header_map: dict[str, list[str]] = {}
            for k, v in raw_headers:
                header_map.setdefault(k.lower(), []).append(v)
            return {
                "url": cur_url,
                "status": status,
                "headers": header_map,
                "body": body,
                "truncated": truncated,
                "redirects": chain,
            }
        finally:
            conn.close()

    raise ValueError(f"Exceeded max redirects ({max_redirects}) starting from {url}")
