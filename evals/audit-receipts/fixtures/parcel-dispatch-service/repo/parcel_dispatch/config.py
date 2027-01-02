"""Configuration loading for parcel-dispatch-service."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ServiceConfig:
    db_path: Path
    spool_dir: Path
    audit_log_path: Path
    host: str = "127.0.0.1"
    port: int = 8080
    rate_limit_per_minute: int = 60
    max_body_bytes: int = 1_048_576
    webhook_secret: str = ""
    depot_tokens: dict[str, str] = field(default_factory=dict)


def _parse_tokens(raw: Any) -> dict[str, str]:
    if isinstance(raw, str):
        parsed = json.loads(raw) if raw.strip() else {}
    elif isinstance(raw, dict):
        parsed = raw
    else:
        raise ValueError("depot_tokens must be a JSON object mapping depot_id to token")

    if not isinstance(parsed, dict):
        raise ValueError("depot_tokens must be a mapping")

    tokens: dict[str, str] = {}
    for depot_id, token in parsed.items():
        if not isinstance(depot_id, str) or not isinstance(token, str) or not token.strip():
            raise ValueError(f"invalid token entry for depot {depot_id!r}")
        tokens[depot_id.strip()] = token.strip()
    return tokens


def load_config(config_path: str | Path | None = None, env: dict[str, str] | None = None) -> ServiceConfig:
    """Load JSON configuration and apply PARCEL_* environment overrides."""
    environ = env if env is not None else dict(os.environ)
    data: dict[str, Any] = {}

    if config_path is not None:
        path = Path(config_path)
        with path.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if not isinstance(loaded, dict):
            raise ValueError("configuration file must contain a JSON object")
        data.update(loaded)

    db_path = Path(environ.get("PARCEL_DB_PATH", data.get("db_path", "./data/dispatch.db")))
    spool_dir = Path(environ.get("PARCEL_SPOOL_DIR", data.get("spool_dir", "./data/spool")))
    audit_log_path = Path(environ.get("PARCEL_AUDIT_LOG", data.get("audit_log_path", "./data/audit.jsonl")))
    host = str(environ.get("PARCEL_HOST", data.get("host", "127.0.0.1")))
    port = int(environ.get("PARCEL_PORT", data.get("port", 8080)))
    rate_limit = int(environ.get("PARCEL_RATE_LIMIT_PER_MINUTE", data.get("rate_limit_per_minute", 60)))
    max_body = int(environ.get("PARCEL_MAX_BODY_BYTES", data.get("max_body_bytes", 1_048_576)))
    webhook_secret = str(environ.get("PARCEL_WEBHOOK_SECRET", data.get("webhook_secret", "")))
    raw_tokens = environ.get("PARCEL_DEPOT_TOKENS", data.get("depot_tokens", {}))
    depot_tokens = _parse_tokens(raw_tokens)

    if rate_limit <= 0:
        raise ValueError("rate_limit_per_minute must be positive")
    if max_body <= 0:
        raise ValueError("max_body_bytes must be positive")

    return ServiceConfig(
        db_path=db_path,
        spool_dir=spool_dir,
        audit_log_path=audit_log_path,
        host=host,
        port=port,
        rate_limit_per_minute=rate_limit,
        max_body_bytes=max_body,
        webhook_secret=webhook_secret,
        depot_tokens=depot_tokens,
    )
