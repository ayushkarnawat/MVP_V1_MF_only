from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.config import settings


class AdminOriginMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"].startswith("/admin/api/") and settings.admin_origin:
            headers = Headers(scope=scope)
            hosts = headers.getlist("host")
            if len(hosts) != 1 or hosts[0].lower() != urlsplit(settings.admin_origin).netloc.lower():
                await JSONResponse({"detail": "Not Found"}, status_code=404)(scope, receive, send)
                return
            if scope["method"] in {"POST", "PUT", "PATCH", "DELETE"} and headers.getlist("origin") != [settings.admin_origin]:
                await JSONResponse({"detail": "origin_denied"}, status_code=403)(scope, receive, send)
                return
        await self.app(scope, receive, send)
