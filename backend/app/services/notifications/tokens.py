"""Account- and kind-bound credentials for email unsubscribe links."""

import base64
import hashlib
import hmac
import json
import uuid

from app.config import settings
from app.services.notifications.kinds import KIND_SEED


def _optional_email(kind: str) -> bool:
    return any(k.key == kind and k.can_turn_off and "email" in k.channels for k in KIND_SEED)


def make_unsubscribe_token(account_id: uuid.UUID, kind: str) -> str:
    if not settings.unsubscribe_secret or not _optional_email(kind):
        raise ValueError("Unsubscribe requires a secret and an optional email kind")
    payload = base64.urlsafe_b64encode(json.dumps(
        {"account_id": str(account_id), "kind": kind}, separators=(",", ":"),
    ).encode()).decode("ascii").rstrip("=")
    signature = hmac.new(settings.unsubscribe_secret.encode(), payload.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def read_unsubscribe_token(token: str) -> tuple[uuid.UUID, str] | None:
    try:
        if not settings.unsubscribe_secret or len(token) > 2048:
            return None
        payload, signature = token.split(".")
        expected = hmac.new(settings.unsubscribe_secret.encode(), payload.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        decoded = base64.b64decode(payload + "=" * (-len(payload) % 4), altchars=b"-_", validate=True)
        data = json.loads(decoded)
        if not isinstance(data, dict) or set(data) != {"account_id", "kind"}:
            return None
        if not isinstance(data["kind"], str) or not _optional_email(data["kind"]):
            return None
        return uuid.UUID(data["account_id"]), data["kind"]
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        return None


def unsubscribe_url(account_id: uuid.UUID, kind: str) -> str:
    origin = settings.export_api_origin or settings.frontend_base_url
    return f"{origin.rstrip('/')}/notifications/unsubscribe/{make_unsubscribe_token(account_id, kind)}"
