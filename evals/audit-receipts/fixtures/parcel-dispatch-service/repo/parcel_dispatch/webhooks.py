"""Carrier webhook signature verification and event processing."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

from parcel_dispatch.db import ParcelStore

SUPPORTED_EVENT_TYPES = frozenset({"delivered", "lost_in_transit", "returned"})


def sign_webhook_payload(secret: str, raw_body: bytes) -> str:
    """Compute the X-Carrier-Signature header value for a raw webhook body."""
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_webhook_signature(
    secret: str,
    raw_body: bytes,
    signature_header: str | None,
) -> bool:
    """Validate an X-Carrier-Signature header using constant-time comparison."""
    if not secret or not signature_header:
        return False
    expected = sign_webhook_payload(secret, raw_body)
    return hmac.compare_digest(expected, signature_header.strip())


def process_carrier_webhook(
    store: ParcelStore,
    secret: str,
    raw_body: bytes,
    signature_header: str | None,
) -> tuple[int, dict[str, Any]]:
    """Authenticate, parse, deduplicate, and apply a carrier status webhook."""
    if not verify_webhook_signature(secret, raw_body, signature_header):
        return 401, {"error": "invalid webhook signature"}

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, {"error": "invalid JSON payload"}

    if not isinstance(payload, dict):
        return 400, {"error": "webhook payload must be a JSON object"}

    event_id = str(payload.get("event_id", "")).strip()
    event_type = str(payload.get("event_type", "")).strip()
    tracking_code = str(payload.get("tracking_code", "")).strip()

    if not event_id or not event_type or not tracking_code:
        return 400, {"error": "event_id, event_type, and tracking_code are required"}

    if event_type not in SUPPORTED_EVENT_TYPES:
        return 400, {"error": f"unsupported event_type: {event_type}"}

    body_hash = hashlib.sha256(raw_body).hexdigest()
    result = store.record_webhook_event_and_apply(
        body_hash=body_hash,
        event_id=event_id,
        event_type=event_type,
        tracking_code=tracking_code,
    )
    if result is None:
        return 404, {"error": f"parcel not found: {tracking_code}"}
    return 200, result
