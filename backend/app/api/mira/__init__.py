"""Discover route groups without a shared registration list."""
from importlib import import_module
from pkgutil import iter_modules

from fastapi import APIRouter
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.services.mira.errors import MiraError


def _from_validation(error: RequestValidationError) -> MiraError:
    """The page reads {code, message}, so a refused shape gets one too. The refused text is never repeated."""
    problems = error.errors()
    if any(item['type'] == 'string_too_long' and item['loc'][-1] == 'text' for item in problems):
        return MiraError('too_long')
    return MiraError('not_found' if any(item['loc'][0] == 'path' for item in problems) else 'failed')


class MiraRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()

        async def handle(request):
            try:
                return await original(request)
            except (MiraError, RequestValidationError) as error:
                if isinstance(error, RequestValidationError):
                    error = _from_validation(error)
                localized = MiraError(error.code, getattr(request.state, 'mira_language', 'en'), text=error.text)
                return JSONResponse(status_code=localized.status_code,
                                    content={'code': localized.code, 'message': localized.message})
        return handle


router = APIRouter(prefix='/mira', tags=['mira'])
for module in sorted(iter_modules(__path__), key=lambda item: item.name):
    group = import_module(f'{__name__}.{module.name}')
    if hasattr(group, 'router'):
        router.include_router(group.router)
