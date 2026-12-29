"""Discover route groups without a shared registration list."""
from importlib import import_module
from pkgutil import iter_modules

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.services.mira.errors import MiraError


class MiraRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()

        async def handle(request):
            try:
                return await original(request)
            except MiraError as error:
                localized = MiraError(error.code, getattr(request.state, 'mira_language', 'en'))
                return JSONResponse(status_code=localized.status_code,
                                    content={'code': localized.code, 'message': localized.message})
        return handle


router = APIRouter(prefix='/mira', tags=['mira'])
for module in sorted(iter_modules(__path__), key=lambda item: item.name):
    group = import_module(f'{__name__}.{module.name}')
    if hasattr(group, 'router'):
        router.include_router(group.router)
