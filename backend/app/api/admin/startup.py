from ipaddress import ip_network
from urllib.parse import urlsplit

from app.config import Settings


def assert_admin_config(settings: Settings) -> None:
    if settings.environment == "development":
        return
    origin = settings.admin_origin
    try:
        parts = urlsplit(origin)
        valid = (parts.scheme == "https" and bool(parts.hostname)
                 and parts.path in ("", "/") and not parts.query and not parts.fragment
                 and parts.username is None and parts.password is None
                 and not any(character.isspace() for character in origin))
        parts.port
    except ValueError:
        valid = False
    if not valid:
        raise RuntimeError("Refusing to start: ADMIN_ORIGIN must be an HTTPS origin.")
    for name in ("admin_origin", "admin_hash_pepper", "admin_worker_token"):
        secret = getattr(settings, name)
        other_values = (getattr(settings, other) for other in type(settings).model_fields if other != name)
        if name != "admin_origin" and (len(secret) < 32 or len(set(secret)) < 8):
            raise RuntimeError(f"Refusing to start: {name.upper()} must have at least 32 random characters.")
        if any(secret == value for value in other_values if isinstance(value, str)):
            raise RuntimeError(f"Refusing to start: {name.upper()} must differ from every other setting.")
    if settings.admin_ip_allowlist:
        try:
            for network in settings.admin_ip_allowlist.split(","):
                ip_network(network.strip())
        except ValueError:
            raise RuntimeError("Refusing to start: ADMIN_IP_ALLOWLIST must contain valid CIDRs.") from None
