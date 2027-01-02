"""HTTP API router and ThreadingHTTPServer adapter."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from typing import Any
from urllib.parse import parse_qs, urlsplit

from parcel_dispatch.audit_log import AuditLogger
from parcel_dispatch.auth import DepotPrincipal, authenticate_request
from parcel_dispatch.carriers import DispatchGateway
from parcel_dispatch.config import ServiceConfig
from parcel_dispatch.db import ParcelStore
from parcel_dispatch.dispatch import dispatch_manifest, export_manifest_csv
from parcel_dispatch.pricing import calculate_postage_cents
from parcel_dispatch.reports import build_billing_report, format_billing_statement
from parcel_dispatch.webhooks import process_carrier_webhook


def _json_response(status: int, payload: Any) -> tuple[int, dict[str, str], bytes]:
    body = json.dumps(payload, sort_keys=True).encode("utf-8")
    return status, {"Content-Type": "application/json; charset=utf-8"}, body


def _text_response(status: int, text: str, content_type: str) -> tuple[int, dict[str, str], bytes]:
    return status, {"Content-Type": content_type}, text.encode("utf-8")


class DispatchApp:
    """In-process HTTP request handler shared by the server and tests."""

    def __init__(
        self,
        config: ServiceConfig,
        *,
        store: ParcelStore | None = None,
        gateway: DispatchGateway | None = None,
        audit_logger: AuditLogger | None = None,
    ) -> None:
        self.config = config
        self.store = store or ParcelStore(config.db_path)
        self.gateway = gateway or DispatchGateway(config.spool_dir)
        self.audit_logger = audit_logger or AuditLogger(config.audit_log_path)

    def _authenticate(self, headers: dict[str, str]) -> DepotPrincipal | None:
        lowered = {k.lower(): v for k, v in headers.items()}
        return authenticate_request(lowered.get("authorization"), self.config.depot_tokens)

    def _parse_json_body(self, body: bytes) -> dict[str, Any]:
        parsed = json.loads(body.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("request body must be a JSON object")
        return parsed

    def handle(
        self,
        method: str,
        raw_path: str,
        headers: dict[str, str],
        body: bytes = b"",
    ) -> tuple[int, dict[str, str], bytes]:
        if len(body) > self.config.max_body_bytes:
            return _json_response(413, {"error": "request body exceeds max_body_bytes"})

        parsed_url = urlsplit(raw_path)
        path = parsed_url.path.rstrip("/") or "/"
        query = parse_qs(parsed_url.query)

        if method == "GET" and path == "/health":
            return _json_response(200, {"status": "ok"})

        if method == "POST" and path == "/webhooks/carrier":
            lowered = {k.lower(): v for k, v in headers.items()}
            status, payload = process_carrier_webhook(
                self.store,
                self.config.webhook_secret,
                body,
                lowered.get("x-carrier-signature"),
            )
            return _json_response(status, payload)

        principal = self._authenticate(headers)
        if principal is None:
            return _json_response(401, {"error": "unauthorized"})

        if path == "/parcels":
            if method == "GET":
                return self._handle_list_parcels(principal, query)
            if method == "POST":
                return self._handle_create_parcel(principal, body)
            return _json_response(405, {"error": "method not allowed"})

        if path.startswith("/parcels/"):
            segments = path.split("/")
            if len(segments) == 3 and method == "GET":
                return self._handle_get_parcel(segments[2])
            if len(segments) == 4 and segments[3] == "cancel" and method == "POST":
                return self._handle_cancel_parcel(principal, segments[2])
            return _json_response(404, {"error": "not found"})

        if path == "/manifests/dispatch" and method == "POST":
            return self._handle_dispatch_manifest(principal, body)

        if path.startswith("/manifests/") and path.endswith("/export") and method == "GET":
            segments = path.split("/")
            if len(segments) == 4:
                return self._handle_export_manifest(principal, segments[2])

        if path == "/reports/billing" and method == "GET":
            return self._handle_billing_report(principal, query)

        return _json_response(404, {"error": "not found"})

    def _handle_list_parcels(self, principal: DepotPrincipal, query: dict[str, list[str]]) -> tuple[int, dict[str, str], bytes]:
        status = query.get("status", [None])[0]
        sort_by = query.get("sort_by", ["created_at"])[0]
        sort_dir = query.get("sort_dir", ["desc"])[0]
        try:
            limit = int(query.get("limit", ["50"])[0])
            offset = int(query.get("offset", ["0"])[0])
            parcels = self.store.list_parcels(
                principal.depot_id, status=status, sort_by=sort_by, sort_dir=sort_dir, limit=limit, offset=offset
            )
        except ValueError as exc:
            return _json_response(400, {"error": str(exc)})
        return _json_response(200, {"depot_id": principal.depot_id, "parcels": parcels})

    def _handle_create_parcel(self, principal: DepotPrincipal, body: bytes) -> tuple[int, dict[str, str], bytes]:
        try:
            data = self._parse_json_body(body)
            recipient_name = str(data["recipient_name"]).strip()
            recipient_address = str(data["recipient_address"]).strip()
            postal_code = str(data["postal_code"]).strip()
            weight_grams = int(data["weight_grams"])
            declared_value_cents = int(data.get("declared_value_cents", 0))
            service_tier = str(data.get("service_tier", "standard")).strip()
            fragile = bool(data.get("fragile", False))
            if not recipient_name or not recipient_address or declared_value_cents < 0:
                raise ValueError("recipient details and non-negative declared_value_cents are required")
            fee_cents = calculate_postage_cents(
                weight_grams=weight_grams, service_tier=service_tier, postal_code=postal_code, fragile=fragile
            )
            parcel = self.store.create_parcel(
                depot_id=principal.depot_id, recipient_name=recipient_name, recipient_address=recipient_address,
                postal_code=postal_code, weight_grams=weight_grams, declared_value_cents=declared_value_cents,
                service_tier=service_tier, fragile=fragile, fee_cents=fee_cents,
            )
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            return _json_response(400, {"error": str(exc)})

        self.audit_logger.log_parcel_event("parcel_created", principal.depot_id, parcel)
        return _json_response(201, parcel)

    def _handle_get_parcel(self, tracking_code: str) -> tuple[int, dict[str, str], bytes]:
        parcel = self.store.get_parcel_by_code(tracking_code)
        if parcel is None:
            return _json_response(404, {"error": "parcel not found"})
        return _json_response(200, parcel)

    def _handle_cancel_parcel(self, principal: DepotPrincipal, tracking_code: str) -> tuple[int, dict[str, str], bytes]:
        try:
            parcel = self.store.cancel_parcel_by_code(tracking_code)
        except ValueError as exc:
            return _json_response(409, {"error": str(exc)})
        if parcel is None:
            return _json_response(404, {"error": "parcel not found"})
        self.audit_logger.log_parcel_event("parcel_cancelled", principal.depot_id, parcel)
        return _json_response(200, parcel)

    def _handle_dispatch_manifest(self, principal: DepotPrincipal, body: bytes) -> tuple[int, dict[str, str], bytes]:
        try:
            data = self._parse_json_body(body)
            raw_codes = data.get("tracking_codes")
            if not isinstance(raw_codes, list) or not all(isinstance(c, str) for c in raw_codes):
                raise ValueError("tracking_codes must be a list of strings")
            carrier_code = str(data.get("carrier_code", "regional-road")).strip() or "regional-road"
            manifest = dispatch_manifest(
                self.store, self.gateway, self.audit_logger,
                depot_id=principal.depot_id, tracking_codes=raw_codes, carrier_code=carrier_code,
            )
        except (ValueError, json.JSONDecodeError) as exc:
            return _json_response(400, {"error": str(exc)})
        return _json_response(201, manifest)

    def _handle_export_manifest(self, principal: DepotPrincipal, manifest_id: str) -> tuple[int, dict[str, str], bytes]:
        loaded = self.store.get_manifest_for_depot(manifest_id, principal.depot_id)
        if loaded is None:
            return _json_response(404, {"error": "manifest not found"})
        return _text_response(200, export_manifest_csv(loaded[0], loaded[1]), "text/csv; charset=utf-8")

    def _handle_billing_report(self, principal: DepotPrincipal, query: dict[str, list[str]]) -> tuple[int, dict[str, str], bytes]:
        report = build_billing_report(self.store, principal.depot_id)
        if query.get("format", ["json"])[0].lower() == "text":
            return _text_response(200, format_billing_statement(report), "text/plain; charset=utf-8")
        return _json_response(200, report)


def create_http_server(app: DispatchApp, host: str, port: int) -> ThreadingHTTPServer:
    """Bind a ThreadingHTTPServer backed by a DispatchApp instance."""

    class _Handler(BaseHTTPRequestHandler):
        def _dispatch(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            if length > app.config.max_body_bytes:
                status, headers, payload = _json_response(413, {"error": "request body too large"})
            else:
                raw_body = self.rfile.read(length) if length > 0 else b""
                status, headers, payload = app.handle(
                    self.command,
                    self.path,
                    dict(self.headers.items()),
                    raw_body,
                )
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            self._dispatch()

        def do_POST(self) -> None:
            self._dispatch()

        def log_message(self, format: str, *args: Any) -> None:
            return

    return ThreadingHTTPServer((host, port), _Handler)
