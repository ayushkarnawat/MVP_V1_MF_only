import logging
from collections.abc import Awaitable, Callable
from urllib.parse import urljoin, urlsplit
from weakref import WeakSet

import httpx

logger = logging.getLogger(__name__)


def _host(value: str) -> str | None:
    if value.startswith(("/", "?", "#")) and not value.startswith("//"):
        return None
    if "://" not in value and not value.startswith("//"):
        if any(char in value for char in "/?#"):
            return None
        value = "//" + value
    host = urlsplit(value).hostname
    if not host or any(char.isspace() for char in host):
        return None
    return host.lower()


def log_if_moved(source: str, request_host: str, location_or_final_host: str | None) -> bool:
    try:
        before = _host(request_host)
        after = _host(location_or_final_host) if location_or_final_host else None
        if before and after and before != after:
            logger.warning("SOURCE_MOVED source=%s from=%s to=%s", source, before, after)
            return True
    except Exception:
        pass
    return False


def moved_hook(source: str) -> Callable[[httpx.Response], Awaitable[None]]:
    logged: WeakSet[httpx.Response] = WeakSet()

    async def hook(response: httpx.Response) -> None:
        try:
            if 300 <= response.status_code < 400:
                location = response.headers.get("Location")
                if location and log_if_moved(source, response.request.url.host, urljoin(str(response.request.url), location)):
                    logged.add(response)
            elif response.history and not any(hop in logged for hop in response.history):
                log_if_moved(source, response.history[0].request.url.host, response.request.url.host)
        except Exception:
            pass

    return hook


def client_hooks(source: str) -> dict[str, list[Callable[[httpx.Response], Awaitable[None]]]]:
    return {"response": [moved_hook(source)]}
