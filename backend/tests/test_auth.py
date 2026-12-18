import json
from base64 import urlsafe_b64encode
from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import httpx
import pytest

from app.core.config import Settings
from app.main import app
from app.providers.mail import send_activation

Record = dict[str, Any]
PASSWORD = "Validated Password 42"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class AppwriteFake:
    def __init__(self) -> None:
        self.rows: dict[str, dict[str, Record]] = {}
        self.users: dict[str, Record] = {}
        self.sessions: dict[str, Record] = {}
        self.tokens: dict[str, str] = {}
        self.next_session = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/v1/").split("/")
        data = json.loads(request.content) if request.content else {}
        method = request.method
        if path[0] == "tablesdb":
            rows = self.rows.setdefault(path[3], {})
            if len(path) == 6:
                row_id = path[5]
                if row_id not in rows:
                    return httpx.Response(404)
                if method == "PATCH":
                    rows[row_id].update(data["data"])
                return httpx.Response(200, json=rows[row_id])
            if method == "POST":
                row_id = data["rowId"]
                if row_id in rows:
                    return httpx.Response(409)
                rows[row_id] = {"$id": row_id, **data["data"]}
                return httpx.Response(201, json=rows[row_id])
            results = list(rows.values())
            for raw in request.url.params.get_list("queries[]"):
                query = json.loads(raw)
                if query["method"] == "equal":
                    results = [row for row in results if row.get(query["attribute"]) in query["values"]]
                elif query["method"] == "orderDesc":
                    results.sort(key=lambda row: row[query["attribute"]], reverse=True)
                elif query["method"] == "limit":
                    results = results[: query["values"][0]]
            return httpx.Response(200, json={"rows": results})
        if path == ["users"] and method == "POST":
            if data["userId"] in self.users:
                return httpx.Response(409)
            user = self.users[data["userId"]] = {"$id": data["userId"], **data}
            return httpx.Response(201, json=user)
        if path[0] == "users":
            if path[2] == "verification":
                self.users[path[1]]["emailVerification"] = data["emailVerification"]
                return httpx.Response(200, json={"$id": path[1]})
            if path[2] == "jwts":
                session_id = data["sessionId"]
                assert self.sessions[session_id]["userId"] == path[1]
                payload = urlsafe_b64encode(json.dumps({"sessionId": session_id}).encode()).decode().rstrip("=")
                token = f"test.{payload}.{len(self.tokens)}"
                self.tokens[token] = session_id
                return httpx.Response(201, json={"jwt": token})
            assert path[2] == "sessions" and method == "DELETE"
            if path[3] not in self.sessions or self.sessions[path[3]]["userId"] != path[1]:
                return httpx.Response(404)
            del self.sessions[path[3]]
            return httpx.Response(204)
        if path == ["account", "sessions", "email"]:
            for user_id, user in self.users.items():
                if user["email"] == data["email"] and user["password"] == data["password"]:
                    self.next_session += 1
                    session_id = f"session-{self.next_session}"
                    now = datetime.now(UTC)
                    session = self.sessions[session_id] = {
                        "$id": session_id,
                        "userId": user_id,
                        "$createdAt": now.isoformat(),
                        "expire": (now + timedelta(days=1)).isoformat(),
                        "secret": f"secret-{session_id}",
                    }
                    return httpx.Response(201, json=session)
            return httpx.Response(401)
        if "X-Appwrite-JWT" in request.headers:
            session = self.sessions.get(self.tokens.get(request.headers["X-Appwrite-JWT"], ""))
            if session is None:
                return httpx.Response(401)
            if path == ["account"]:
                user = self.users[session["userId"]]
                return httpx.Response(200, json={
                    "$id": session["userId"], "status": True, "emailVerification": user["emailVerification"],
                })
            assert path == ["account", "sessions", session["$id"]]
            return httpx.Response(200, json=session)
        assert path == ["account", "sessions", "current"]
        for session in self.sessions.values():
            if session["secret"] == request.headers.get("X-Appwrite-Session"):
                return httpx.Response(200, json=session)
        return httpx.Response(401)


@pytest.mark.anyio
async def test_email_activation_and_session_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    messages: list[tuple[str, str]] = []

    async def mail(_settings: Settings, recipient: str, password: str) -> None:
        messages.append((recipient, password))

    provider = AppwriteFake()
    monkeypatch.setattr("app.accounts.send_activation", mail)
    monkeypatch.setattr(app.state, "settings", Settings(
        _env_file=None,
        appwrite_endpoint="https://test.cloud.appwrite.io/v1",
        appwrite_project_id="test",
        appwrite_database_id="db",
        appwrite_api_key="fake",
        qivo_auth_origin="https://web.test",
    ), raising=False)
    monkeypatch.setattr(app.state, "auth_attempts", OrderedDict(), raising=False)
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(provider)) as admin,
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://api.test/api/v1/") as client,
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://api.test/api/v1/") as other,
    ):
        monkeypatch.setattr(app.state, "auth_http", admin, raising=False)
        email = "user@example.com"
        result = await client.post("accounts", json={"email": email, "account_name": "Qivo Test", "consent_version": "1"})
        assert result.status_code == 202
        assert messages[0][0] == email
        temporary = messages[0][1]
        assert temporary not in str(provider.rows)
        assert not provider.users
        assert (await client.post("sessions", json={"email": email, "password": temporary})).status_code == 401
        assert (await client.post("accounts/verification-requests", json={"email": email})).status_code == 202
        assert len(messages) == 1
        proof = {"email": email, "temporary_password": temporary}
        result = await client.post("accounts/verify", json=proof)
        assert result.json() == {"next_step": "set_password"}
        assert (await client.post("accounts/activate", json=proof | {"new_password": temporary})).status_code == 422
        result = await client.post("accounts/activate", json=proof | {"new_password": PASSWORD})
        assert result.status_code == 200
        assert (await client.post("accounts/verify", json=proof)).status_code == 401
        credentials = {"email": email, "password": PASSWORD}
        result = await client.post("sessions", json=credentials)
        assert result.status_code == 200
        assert "HttpOnly" in result.headers["set-cookie"]
        assert "Secure" in result.headers["set-cookie"]
        jwt = result.json()["access_token"]
        assert (await client.get("sessions/current", headers={"Authorization": f"Bearer {jwt}"})).status_code == 200
        assert (await client.post("sessions/refresh", headers={"Origin": "https://foreign.test"})).status_code == 403
        result = await client.post("sessions/refresh", headers={"Origin": "https://web.test"})
        assert result.status_code == 200
        current = result.json()["access_token"]
        session_rows = provider.rows["account_jwt_auth"]
        activity = session_rows["session-1"]["last_activity_at"]
        session_rows["session-1"]["last_activity_at"] = (datetime.now(UTC) - timedelta(minutes=31)).isoformat()
        assert (await client.post("sessions/refresh")).status_code == 401
        session_rows["session-1"]["last_activity_at"] = activity
        session_rows["foreign"] = {"account_id": "other-owner"}
        assert (await client.delete("me/sessions/foreign", headers={"Authorization": f"Bearer {current}"})).status_code == 404
        result = await other.post("sessions", json=credentials)
        assert result.status_code == 200
        other_jwt = result.json()["access_token"]
        assert (await client.delete("me/sessions/session-2", headers={"Authorization": f"Bearer {current}"})).status_code == 204
        assert (await other.get("sessions/current", headers={"Authorization": f"Bearer {other_jwt}"})).status_code == 401
        assert (await client.delete("sessions/current")).status_code == 204
        assert (await client.post("sessions/refresh")).status_code == 401
        assert (await client.get("sessions/current", headers={"Authorization": f"Bearer {current}"})).status_code == 401


@pytest.mark.anyio
async def test_invalid_auth_payload_does_not_echo_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.check_appwrite", lambda _: "ok")
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://api.test") as client,
    ):
        secret = "too-short"
        response = await client.post("/api/v1/accounts/activate", json={
            "email": "user@example.com", "temporary_password": "valid", "new_password": secret,
        })
        assert response.status_code == 422
        assert secret not in response.text


@pytest.mark.anyio
async def test_activation_email_uses_authenticated_tls_smtp(monkeypatch: pytest.MonkeyPatch) -> None:
    smtp = MagicMock()
    connected = smtp.return_value.__enter__.return_value
    monkeypatch.setattr("app.providers.mail.smtplib.SMTP_SSL", smtp)
    settings = Settings(_env_file=None, smtp_host="smtp.example.com", smtp_port=465,
                        smtp_user="qivo@example.com", smtp_password="example-app-password")
    await send_activation(settings, "user@example.com", "temporary-example")
    assert smtp.call_args.args == ("smtp.example.com", 465)
    assert smtp.call_args.kwargs["context"].check_hostname
    connected.login.assert_called_once_with("qivo@example.com", "example-app-password")
    message = connected.send_message.call_args.args[0]
    assert message["To"].addresses[0].addr_spec == "user@example.com"
    assert "temporary-example" in message.get_content()
    assert "Choose a new password" in message.get_content()
