from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import get_db
from app.core.errors import ApiError, build_error_response
from app.modules.admin_auth.dependencies import (
    get_current_admin,
    get_request_settings,
    verify_csrf_origin,
)
from app.modules.admin_auth.models import AdminUser
from app.modules.admin_auth.schemas import (
    AdminLoginRequest,
    AdminUserResponse,
    LoginResponse,
    RefreshResponse,
)
from app.modules.admin_auth.service import AdminAuthService

router = APIRouter(prefix="/api/v1/admin/auth", tags=["admin-auth"])


def _set_refresh_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.admin_refresh_cookie_name,
        value=raw_token,
        max_age=settings.admin_refresh_token_expire_days * 86400,
        path=settings.admin_refresh_cookie_path,
        httponly=True,
        secure=settings.admin_refresh_cookie_secure,
        samesite=settings.admin_refresh_cookie_samesite,
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.admin_refresh_cookie_name,
        path=settings.admin_refresh_cookie_path,
        httponly=True,
        secure=settings.admin_refresh_cookie_secure,
        samesite=settings.admin_refresh_cookie_samesite,
    )


@router.post("/login", response_model=LoginResponse)
async def login_admin(
    payload: AdminLoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> LoginResponse:
    service = AdminAuthService(db, settings)
    admin, access_token, raw_refresh = await service.authenticate_and_issue_tokens(
        payload.email,
        payload.password,
    )
    _set_refresh_cookie(response, raw_refresh, settings)
    return LoginResponse(
        access_token=access_token,
        admin=AdminUserResponse.model_validate(admin),
    )


@router.post(
    "/refresh",
    response_model=RefreshResponse,
    dependencies=[Depends(verify_csrf_origin)],
)
async def refresh_admin_session(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> RefreshResponse | Response:
    raw_refresh = request.cookies.get(settings.admin_refresh_cookie_name)
    service = AdminAuthService(db, settings)
    try:
        admin, access_token, new_raw_refresh = await service.rotate_refresh_token(raw_refresh)
    except ApiError as exc:
        err_resp = build_error_response(
            request,
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
            headers=exc.headers,
        )
        _clear_refresh_cookie(err_resp, settings)
        return err_resp

    _set_refresh_cookie(response, new_raw_refresh, settings)
    return RefreshResponse(
        access_token=access_token,
        admin=AdminUserResponse.model_validate(admin),
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_csrf_origin)],
)
async def logout_admin(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> Response:
    raw_refresh = request.cookies.get(settings.admin_refresh_cookie_name)
    service = AdminAuthService(db, settings)
    await service.logout_session(raw_refresh)
    resp = Response(status_code=status.HTTP_204_NO_CONTENT)
    _clear_refresh_cookie(resp, settings)
    return resp


@router.get("/me", response_model=AdminUserResponse)
async def get_admin_profile(
    admin: AdminUser = Depends(get_current_admin),
) -> AdminUserResponse:
    return AdminUserResponse.model_validate(admin)
