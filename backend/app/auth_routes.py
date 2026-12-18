"""Authentication HTTP contracts and cookie handling."""

import re
from collections import OrderedDict
from time import monotonic
from typing import Annotated, Literal

from fastapi import APIRouter, Cookie, Depends, HTTPException, Path, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AfterValidator, BaseModel, Field, SecretStr

from app.accounts import Accounts, AuthError
from app.providers.auth import AppwriteAuth, AppwriteFailure

COOKIE = "qivo_session"
COOKIE_PATH = "/api/v1/sessions"
bearer = HTTPBearer(bearerFormat="JWT", auto_error=False)
router = APIRouter(prefix="/api/v1", tags=["authentication"], max_body_size=4096)


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    local, _, domain = email.partition("@")
    if (
        len(local) > 64
        or not re.fullmatch(r"[a-z0-9_+%'-]+(?:\.[a-z0-9_+%'-]+)*", local)
        or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", domain)
    ):
        raise ValueError("Enter a valid email address")
    return email


type Email = Annotated[str, Field(max_length=254, json_schema_extra={"format": "email"}), AfterValidator(normalize_email)]
type Password = Annotated[SecretStr, Field(min_length=12, max_length=128)]
type TemporaryPassword = Annotated[SecretStr, Field(min_length=1, max_length=128)]
type SessionCookie = Annotated[str, Cookie(alias=COOKIE, max_length=512)]
type SessionId = Annotated[str, Path(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,35}$")]


class EmailRequest(BaseModel):
    email: Email


class RegisterRequest(EmailRequest):
    account_name: Annotated[str, Field(min_length=1, max_length=120, pattern=r"\S")]
    consent_version: Annotated[str, Field(min_length=1, max_length=80)]


class VerifyRequest(EmailRequest):
    temporary_password: TemporaryPassword


class ActivateRequest(VerifyRequest):
    new_password: Password


class SignInRequest(EmailRequest):
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class Accepted(BaseModel):
    status: Literal["accepted"] = "accepted"


class Verified(BaseModel):
    next_step: Literal["set_password"] = "set_password"


class Activated(BaseModel):
    status: Literal["active"] = "active"


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = 900


class SessionStatus(BaseModel):
    account_id: str
    session_id: str


async def accounts(request: Request) -> Accounts:
    return Accounts(AppwriteAuth(request.app.state.auth_http, request.app.state.settings))


type AccountService = Annotated[Accounts, Depends(accounts)]


async def check_origin(request: Request, service: AccountService) -> None:
    origin = request.headers.get("origin")
    same_origin = f"{request.url.scheme}://{request.url.netloc}"
    if origin and origin not in (same_origin, service.provider.settings.qivo_auth_origin):
        raise HTTPException(403, "Origin not allowed")


async def limit_public_auth(request: Request) -> None:
    """Bound unauthenticated attempts per client in this process."""
    client = request.client.host if request.client else "unknown"
    counters: OrderedDict[str, tuple[float, int]] = request.app.state.auth_attempts
    now = monotonic()
    while counters and next(iter(counters.values()))[0] + 60 <= now:
        counters.popitem(last=False)
    if client not in counters and len(counters) >= 4096:
        raise HTTPException(429, "Try again shortly")
    started, count = counters.get(client, (now, 0))
    if count >= 24:
        raise HTTPException(429, "Try again shortly")
    counters[client] = (started, count + 1)


PUBLIC_AUTH = [Depends(check_origin), Depends(limit_public_auth)]


async def authenticated(
    service: AccountService, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> tuple[str, str]:
    if credentials is None or len(credentials.credentials) > 4096:
        raise AuthError(401, "Invalid or expired credentials")
    return await service.current(jwt=credentials.credentials)


type Identity = Annotated[tuple[str, str], Depends(authenticated)]


@router.post("/accounts", status_code=202, operation_id="registerAccount", dependencies=PUBLIC_AUTH)
async def register(data: RegisterRequest, service: AccountService) -> Accepted:
    await service.register(data.email, data.account_name.strip(), data.consent_version)
    return Accepted()


@router.post(
    "/accounts/verification-requests", status_code=202, operation_id="resendActivation", dependencies=PUBLIC_AUTH,
)
async def resend(data: EmailRequest, service: AccountService) -> Accepted:
    await service.resend(data.email)
    return Accepted()


@router.post("/accounts/verify", operation_id="verifyActivationPassword", dependencies=PUBLIC_AUTH)
async def verify(data: VerifyRequest, service: AccountService) -> Verified:
    await service.check_temporary(data.email, data.temporary_password.get_secret_value())
    return Verified()


@router.post("/accounts/activate", operation_id="activateAccount", dependencies=PUBLIC_AUTH)
async def activate(data: ActivateRequest, service: AccountService) -> Activated:
    await service.activate(data.email, data.temporary_password.get_secret_value(), data.new_password.get_secret_value())
    return Activated()


@router.post("/sessions", operation_id="signIn", dependencies=PUBLIC_AUTH)
async def sign_in(data: SignInRequest, service: AccountService, response: Response) -> Token:
    access_token, secret = await service.sign_in(data.email, data.password.get_secret_value())
    response.set_cookie(
        COOKIE, secret, max_age=86400, path=COOKIE_PATH, httponly=True,
        secure=service.provider.settings.qivo_secure_cookies, samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=access_token)


@router.post("/sessions/refresh", operation_id="refreshAccessToken", dependencies=[Depends(check_origin)])
async def refresh(service: AccountService, response: Response, session: SessionCookie = "") -> Token:
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=await service.refresh(session))


@router.get("/sessions/current", operation_id="validateAccessToken")
async def validate(identity: Identity, response: Response) -> SessionStatus:
    response.headers["Cache-Control"] = "no-store"
    return SessionStatus(account_id=identity[0], session_id=identity[1])


@router.delete("/sessions/current", status_code=204, operation_id="signOut", dependencies=[Depends(check_origin)])
async def sign_out(service: AccountService, response: Response, session: SessionCookie = "") -> None:
    await service.sign_out(session)
    response.delete_cookie(COOKIE, path=COOKIE_PATH, secure=service.provider.settings.qivo_secure_cookies)


@router.delete("/me/sessions/{id}", status_code=204, operation_id="revokeSession")
async def revoke(id: SessionId, identity: Identity, service: AccountService, response: Response) -> None:
    try:
        await service.revoke_owned(identity[0], id)
    except AppwriteFailure as error:
        if error.status == 404:
            raise AuthError(404, "Session not found") from None
        raise
    if id == identity[1]:
        response.delete_cookie(COOKIE, path=COOKIE_PATH, secure=service.provider.settings.qivo_secure_cookies)
