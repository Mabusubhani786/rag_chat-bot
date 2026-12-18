"""Qivo account enrollment and Appwrite-backed sessions."""

import json
import logging
import re
from base64 import urlsafe_b64decode
from binascii import Error as Base64Error
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from hmac import compare_digest
from secrets import token_urlsafe
from uuid import uuid4

from app.providers.auth import AppwriteAuth, AppwriteFailure, Record
from app.providers.mail import MailUnavailable, send_activation

logger = logging.getLogger(__name__)
JWT_SECONDS = 900
SESSION_LIFETIME = timedelta(hours=24)
IDLE_TIMEOUT = timedelta(minutes=30)
ACTIVATION_KIND = "account_activation"
INVALID_AUTH = "Invalid or expired credentials"


class AuthError(RuntimeError):
    def __init__(self, status: int, message: str) -> None:
        self.status = status
        self.message = message


def timestamp(record: Record, key: str) -> datetime:
    value = record.get(key)
    if not isinstance(value, str):
        raise AuthError(401, INVALID_AUTH)
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise AuthError(401, INVALID_AUTH) from None
    if parsed.tzinfo is None:
        raise AuthError(401, INVALID_AUTH)
    return parsed


def identifier(record: Record, key: str = "$id") -> str:
    value = record.get(key)
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,35}", value):
        raise AppwriteFailure(502)
    return value


def audit_fields(now: datetime) -> Record:
    return {"uuid": str(uuid4()), "created_date": now.isoformat(), "updated_time": now.isoformat()}


def equal(attribute: str, value: str) -> Record:
    return {"method": "equal", "attribute": attribute, "values": [value]}


def limit(count: int) -> Record:
    return {"method": "limit", "values": [count]}


def check_active(account: Record, consent_version: str) -> None:
    if (
        account.get("status") != "active"
        or not account.get("email_verified_at")
        or account.get("consent_version") != consent_version
    ):
        raise AuthError(401, INVALID_AUTH)


def verified_jwt_session(token: str) -> str:
    """Read the session claim after Appwrite has authenticated the JWT."""
    try:
        payload = token.split(".")[1]
        claims = json.loads(urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if isinstance(claims, dict):
            return identifier(claims, "sessionId")
    except (IndexError, ValueError, Base64Error, AppwriteFailure):
        pass
    raise AuthError(401, INVALID_AUTH)


class Accounts:
    def __init__(self, provider: AppwriteAuth) -> None:
        self.provider = provider

    async def by_email(self, email: str) -> Record | None:
        rows = await self.provider.rows("account", [equal("email", email), limit(1)])
        return rows[0] if rows else None

    async def register(self, email: str, name: str, consent_version: str) -> None:
        if consent_version != self.provider.settings.qivo_consent_version:
            raise AuthError(422, "Accept the current notice before registering")
        account = await self.by_email(email)
        if account is None:
            now = datetime.now(UTC)
            try:
                account = await self.provider.create_row(
                    "account", str(uuid4()),
                    audit_fields(now) | {
                        "email": email,
                        "account_name": name,
                        "status": "pending_verification",
                        "consent_version": consent_version,
                        "consented_at": now.isoformat(),
                    },
                )
            except AppwriteFailure as error:
                if error.status == 409:
                    return
                raise
        await self._issue(account)

    async def resend(self, email: str) -> None:
        account = await self.by_email(email)
        if account is not None:
            await self._issue(account)

    async def _activations(self, account_id: str, count: int) -> list[Record]:
        return await self.provider.rows(
            "work_item",
            [
                equal("owner_id", account_id),
                equal("kind", ACTIVATION_KIND),
                {"method": "orderDesc", "attribute": "created_date"},
                limit(count),
            ],
        )

    async def _issue(self, account: Record) -> None:
        now = datetime.now(UTC)
        if account.get("status") != "pending_verification":
            return
        cutoff = timestamp(account, "created_date") + timedelta(days=7)
        if now >= cutoff:
            return
        account_id = identifier(account)
        recent = await self._activations(account_id, 5)
        if recent and now - timestamp(recent[0], "created_date") < timedelta(minutes=1):
            return
        if len(recent) == 5 and now - timestamp(recent[-1], "created_date") < timedelta(hours=1):
            return
        temporary = token_urlsafe(24)
        operation = sha256(f"{ACTIVATION_KIND}:{account_id}:{int(now.timestamp()) // 60}".encode()).hexdigest()
        try:
            action = await self.provider.create_row(
                "work_item", operation[:32],
                audit_fields(now) | {
                    "owner_id": account_id,
                    "target_id": account_id,
                    "kind": ACTIVATION_KIND,
                    "operation_key": operation,
                    "state": "pending",
                    "expires_at": min(cutoff, now + timedelta(hours=24)).isoformat(),
                    "verifier_digest": sha256(temporary.encode()).hexdigest(),
                    "fence": 0,
                    "attempt_no": 1,
                },
            )
        except AppwriteFailure as error:
            if error.status == 409:
                return
            raise
        state = "sent"
        try:
            await send_activation(self.provider.settings, str(account["email"]), temporary)
        except MailUnavailable:
            state = "delivery_failed"
            logger.warning("Qivo activation email could not be delivered")
        await self.provider.update_row("work_item", identifier(action), {
            "state": state, "updated_time": datetime.now(UTC).isoformat(),
        })

    async def check_temporary(self, email: str, temporary: str) -> tuple[Record, Record]:
        account = await self.by_email(email)
        if account is None or account.get("status") != "pending_verification":
            raise AuthError(401, INVALID_AUTH)
        actions = await self._activations(identifier(account), 1)
        now = datetime.now(UTC)
        if not actions:
            raise AuthError(401, INVALID_AUTH)
        action = actions[0]
        digest = action.get("verifier_digest")
        if (
            action.get("consumed_at")
            or timestamp(action, "expires_at") <= now
            or not isinstance(digest, str)
            or not compare_digest(digest, sha256(temporary.encode()).hexdigest())
        ):
            raise AuthError(401, INVALID_AUTH)
        return account, action

    async def activate(self, email: str, temporary: str, new_password: str) -> None:
        if not new_password.strip() or new_password == temporary:
            raise AuthError(422, "Choose a different password")
        account, action = await self.check_temporary(email, temporary)
        account_id = identifier(account)
        try:
            created = await self.provider.request("POST", "/users", data={
                "userId": account_id, "email": email, "password": new_password, "name": account["account_name"],
            })
            if identifier(created) != account_id:
                raise AppwriteFailure(502)
        except AppwriteFailure as error:
            if error.status != 409:
                raise
            # Recover only if this exact user was created by a previous activation with the same password.
            session = await self.password_session(email, new_password)
            try:
                if identifier(session, "userId") != account_id:
                    raise AuthError(409, "Activation could not be completed")
            finally:
                await self.revoke(identifier(session, "userId"), identifier(session))
        await self.provider.request("PATCH", f"/users/{account_id}/verification", data={"emailVerification": True})
        now = datetime.now(UTC).isoformat()
        await self.provider.update_row("account", account_id, {
            "status": "active", "email_verified_at": now, "updated_time": now,
        })
        try:
            await self.provider.update_row("work_item", identifier(action), {
                "consumed_at": now, "verifier_digest": None, "updated_time": now,
            })
        except AppwriteFailure:
            # The active profile already prevents this verifier from being used again.
            logger.warning("Qivo activation verifier cleanup deferred")

    async def password_session(self, email: str, password: str) -> Record:
        try:
            return await self.provider.request("POST", "/account/sessions/email", data={
                "email": email, "password": password, "duration": int(SESSION_LIFETIME.total_seconds()),
            })
        except AppwriteFailure as error:
            if error.status in (400, 401, 404):
                raise AuthError(401, INVALID_AUTH) from None
            raise

    async def sign_in(self, email: str, password: str) -> tuple[str, str]:
        account = await self.by_email(email)
        if account is None:
            raise AuthError(401, INVALID_AUTH)
        check_active(account, self.provider.settings.qivo_consent_version)
        session = await self.password_session(email, password)
        owner, session_id = identifier(session, "userId"), identifier(session)
        try:
            if owner != identifier(account) or not isinstance(session.get("secret"), str) or not session["secret"]:
                raise AuthError(401, INVALID_AUTH)
            started = timestamp(session, "$createdAt")
            now = datetime.now(UTC)
            token = await self._jwt(owner, session_id)
            await self.provider.create_row("account_jwt_auth", session_id, audit_fields(now) | {
                "account_id": owner,
                "appwrite_session_id": session_id,
                "session_started_at": started.isoformat(),
                "last_activity_at": now.isoformat(),
                "reauthenticated_at": now.isoformat(),
                "jwt_issued_at": now.isoformat(),
                "jwt_expires_at": (now + timedelta(seconds=JWT_SECONDS)).isoformat(),
            })
        except (AuthError, AppwriteFailure):
            await self.revoke(owner, session_id)
            raise
        return token, str(session["secret"])

    async def _jwt(self, owner: str, session_id: str) -> str:
        result = await self.provider.request("POST", f"/users/{owner}/jwts", data={
            "sessionId": session_id, "duration": JWT_SECONDS,
        })
        token = result.get("jwt")
        if not isinstance(token, str) or not token:
            raise AppwriteFailure(502)
        return token

    async def current(self, *, secret: str = "", jwt: str = "") -> tuple[str, str]:
        if not (secret or jwt):
            raise AuthError(401, INVALID_AUTH)
        try:
            if jwt:
                user = await self.provider.request("GET", "/account", jwt=jwt)
                session_id = verified_jwt_session(jwt)
                session = await self.provider.request("GET", f"/account/sessions/{session_id}", jwt=jwt)
                if (
                    user.get("status") is not True
                    or user.get("emailVerification") is not True
                    or identifier(user) != identifier(session, "userId")
                    or identifier(session) != session_id
                ):
                    raise AuthError(401, INVALID_AUTH)
            else:
                session = await self.provider.request("GET", "/account/sessions/current", session=secret)
            owner, session_id = identifier(session, "userId"), identifier(session)
            account = await self.provider.row("account", owner)
            metadata = await self.provider.row("account_jwt_auth", session_id)
        except AppwriteFailure as error:
            if error.status in (401, 404):
                raise AuthError(401, INVALID_AUTH) from None
            raise
        check_active(account, self.provider.settings.qivo_consent_version)
        now = datetime.now(UTC)
        if (
            metadata.get("account_id") != owner
            or metadata.get("revoked_at")
            or now >= timestamp(metadata, "session_started_at") + SESSION_LIFETIME
            or now >= timestamp(metadata, "last_activity_at") + IDLE_TIMEOUT
            or now >= timestamp(session, "expire")
        ):
            raise AuthError(401, INVALID_AUTH)
        if jwt:
            await self.provider.update_row("account_jwt_auth", session_id, {
                "last_activity_at": now.isoformat(), "updated_time": now.isoformat(),
            })
        return owner, session_id

    async def refresh(self, secret: str) -> str:
        owner, session_id = await self.current(secret=secret)
        token = await self._jwt(owner, session_id)
        now = datetime.now(UTC)
        await self.provider.update_row("account_jwt_auth", session_id, {
            "jwt_issued_at": now.isoformat(),
            "jwt_expires_at": (now + timedelta(seconds=JWT_SECONDS)).isoformat(),
            "updated_time": now.isoformat(),
        })
        return token

    async def revoke(self, owner: str, session_id: str) -> None:
        try:
            await self.provider.request("DELETE", f"/users/{owner}/sessions/{session_id}")
        except AppwriteFailure as error:
            if error.status != 404:
                raise

    async def revoke_owned(self, owner: str, session_id: str) -> None:
        metadata = await self.provider.row("account_jwt_auth", session_id)
        if metadata.get("account_id") != owner:
            raise AuthError(404, "Session not found")
        await self.revoke(owner, session_id)
        now = datetime.now(UTC).isoformat()
        await self.provider.update_row("account_jwt_auth", session_id, {"revoked_at": now, "updated_time": now})

    async def sign_out(self, secret: str) -> None:
        if not secret:
            return
        try:
            session = await self.provider.request("GET", "/account/sessions/current", session=secret)
        except AppwriteFailure as error:
            if error.status in (401, 404):
                return
            raise
        await self.revoke_owned(identifier(session, "userId"), identifier(session))
