"""Bearer token authentication for regional depot API clients."""

from __future__ import annotations

from dataclasses import dataclass
import hmac


@dataclass(frozen=True)
class DepotPrincipal:
    depot_id: str


def extract_bearer_token(auth_header: str | None) -> str | None:
    """Parse an Authorization header and return the bearer token if well-formed."""
    if not auth_header:
        return None
    parts = auth_header.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token if token else None


def authenticate_request(
    auth_header: str | None,
    depot_tokens: dict[str, str],
) -> DepotPrincipal | None:
    """Resolve an Authorization header to a DepotPrincipal using constant-time comparison."""
    candidate = extract_bearer_token(auth_header)
    if not candidate or not depot_tokens:
        return None

    matched_depot: str | None = None
    for depot_id, expected_token in depot_tokens.items():
        if hmac.compare_digest(candidate, expected_token):
            matched_depot = depot_id

    if matched_depot is None:
        return None
    return DepotPrincipal(depot_id=matched_depot)
