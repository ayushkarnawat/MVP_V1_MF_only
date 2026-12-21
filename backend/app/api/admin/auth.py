from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.api.admin.deps import ANY_ADMIN, require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import session, signin
from app.services.auth.device_info import get_client_ip


router = APIRouter(prefix="/admin/api/auth", tags=["admin-auth"])


class EmailRequest(BaseModel):
    email: str = Field(max_length=320)

    @field_validator("email")
    @classmethod
    def normalized_email(cls, value: str) -> str:
        return signin.normalize_email(value)


class CodeRequest(BaseModel):
    code: str = Field(min_length=1, max_length=128)


def _http(error: signin.SigninError) -> HTTPException:
    headers = {"Retry-After": str(error.retry_after)} if error.retry_after is not None else None
    return HTTPException(error.status_code, error.detail, headers=headers)


@router.post("/email/request", status_code=202)
def request_email(body: EmailRequest, request: Request, db: Session = Depends(get_db)) -> JSONResponse:
    try:
        token = signin.request_email(db, body.email, ip=get_client_ip(request),
                                     user_agent=request.headers.get("user-agent"), now=datetime.now(timezone.utc))
    except signin.SigninError as error:
        raise _http(error) from None
    response = JSONResponse({"sent": True}, status_code=202)
    session.set_cookie(response, token)
    return response


@router.post("/email/verify", status_code=204)
def verify_email(body: CodeRequest, request: Request, db: Session = Depends(get_db)) -> Response:
    try:
        token = signin.verify_email(db, request.cookies.get(session.ADMIN_COOKIE, ""), body.code,
                                    ip=get_client_ip(request), now=datetime.now(timezone.utc))
    except signin.SigninError as error:
        raise _http(error) from None
    response = Response(status_code=204)
    session.set_cookie(response, token)
    return response


@router.post("/sign-out", status_code=204)
def sign_out(request: Request, admin: AdminUser = Depends(require_admin(ANY_ADMIN, touch=False)),
             db: Session = Depends(get_db)) -> Response:
    try:
        signin.sign_out(db, request.cookies.get(session.ADMIN_COOKIE, ""),
                        ip=get_client_ip(request), now=datetime.now(timezone.utc))
    except signin.SigninError as error:
        raise HTTPException(error.status_code, error.detail) from None
    response = Response(status_code=204)
    response.delete_cookie(session.ADMIN_COOKIE, path="/", secure=True, httponly=True, samesite="strict")
    return response
