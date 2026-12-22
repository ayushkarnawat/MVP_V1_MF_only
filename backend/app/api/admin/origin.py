from urllib.parse import urlsplit

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config import settings
from app.services.admin.audit import request_reason


class AdminOriginMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/admin/api/"):
            await self.app(scope, receive, send)
            return

        async def private_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["Cache-Control"] = "no-store"
            await send(message)

        headers = Headers(scope=scope)
        if settings.admin_origin:
            hosts = headers.getlist("host")
            if len(hosts) != 1 or hosts[0].lower() != urlsplit(settings.admin_origin).netloc.lower():
                await JSONResponse({"detail": "Not Found"}, status_code=404)(scope, receive, private_send)
                return
        if scope["path"].startswith("/admin/api/collector/"):
            expected = settings.collector_extension_origin
            if (not expected or b"%" in scope.get("raw_path", b"")
                    or ".." in scope["path"] or "//" in scope["path"]):
                await JSONResponse({"detail": "Not Found"}, status_code=404)(scope, receive, private_send)
                return
            origins = headers.getlist("origin")
            if ((scope["method"] in {"POST", "PUT", "PATCH", "DELETE"} or origins)
                    and origins != [expected]):
                await JSONResponse({"detail": "origin_denied"}, status_code=403)(scope, receive, private_send)
                return
        elif settings.admin_origin:
            # Browsers send Origin without a trailing slash; the start-up check accepts
            # ADMIN_ORIGIN with one, so compare without it.
            expected = settings.admin_origin[:-1] if settings.admin_origin.endswith("/") else settings.admin_origin
            if scope["method"] in {"POST", "PUT", "PATCH", "DELETE"} and headers.getlist("origin") != [expected]:
                await JSONResponse({"detail": "origin_denied"}, status_code=403)(scope, receive, private_send)
                return
        reasons = headers.getlist("x-admin-reason")
        if reasons and (len(reasons) != 1 or not reasons[0].strip() or len(reasons[0]) > 2000):
            await JSONResponse({"detail": "reason_required"}, status_code=422)(scope, receive, private_send)
            return
        token = request_reason.set(reasons[0].strip() if reasons else None)
        try:
            await self.app(scope, receive, private_send)
        finally:
            request_reason.reset(token)
