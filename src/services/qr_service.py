import base64
import hashlib
import hmac


def make_token(secret: str, now_ts: float, window: int = 30) -> str:
    """Create a 10-char rotating HMAC-SHA256 token for the current time window."""
    step = int(now_ts // window)
    digest = hmac.new(
        secret.encode("utf-8"), str(step).encode("utf-8"), hashlib.sha256
    ).digest()
    return base64.b32encode(digest).decode("ascii").rstrip("=")[:10]


def verify_token(
    secret: str, token: str, now_ts: float, window: int = 30, grace: int = 1
) -> bool:
    """Verify token against current and prior grace windows using constant-time compare."""
    cleaned = (token or "").strip().upper()
    if not secret or not cleaned:
        return False
    for offset in range(grace + 1):
        expected = make_token(secret, now_ts - offset * window, window=window)
        if hmac.compare_digest(cleaned, expected):
            return True
    return False


def checkin_link(app_domain: str, session_id: int, token: str) -> str:
    """Build the full ?checkin= URL encoded in the live session QR code."""
    return f"{app_domain.rstrip('/')}/?checkin={session_id}.{token}"


def parse_checkin(value: str) -> tuple[int, str] | None:
    """Parse '<session_id>.<token>' or return None if malformed."""
    cleaned = (value or "").strip()
    if "." not in cleaned:
        return None
    left, right = cleaned.split(".", 1)
    if not left.isdigit():
        return None
    session_id = int(left)
    token = right.strip().upper()
    if session_id <= 0 or not token or not token.isalnum():
        return None
    return session_id, token
