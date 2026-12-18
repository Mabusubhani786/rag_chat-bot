import httpx
import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.providers import qivo


@pytest.mark.parametrize(("code", "expected"), [(200, "ok"), (401, "credentials rejected")])
def test_cloudinary_ping(code: int, expected: str, monkeypatch: pytest.MonkeyPatch) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://api.cloudinary.com/v1_1/sample/ping"
        assert request.headers["Authorization"].startswith("Basic ")
        return httpx.Response(code, json={"status": "ok", "detail": "sensitive provider data"})

    client = httpx.Client(transport=httpx.MockTransport(respond))
    monkeypatch.setattr(httpx, "Client", lambda **_: client)

    assert qivo.check_cloudinary(SecretStr("cloudinary://key:secret@sample")) == expected


@pytest.mark.parametrize(("code", "expected"), [(200, "ok"), (404, "database ID qivo not found")])
def test_appwrite_database_lookup(code: int, expected: str, monkeypatch: pytest.MonkeyPatch) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://sgp.cloud.appwrite.io/v1/tablesdb/qivo"
        assert request.headers["X-Appwrite-Project"] == "test-project"
        assert request.headers["X-Appwrite-Key"] == "test-key"
        return httpx.Response(code, json={"$id": "qivo"})

    client = httpx.Client(transport=httpx.MockTransport(respond))
    monkeypatch.setattr(httpx, "Client", lambda **_: client)
    settings = Settings(
        appwrite_endpoint="https://sgp.cloud.appwrite.io/v1",
        appwrite_project_id="test-project",
        appwrite_api_key=SecretStr("test-key"),
        appwrite_database_id="qivo",
    )

    assert qivo.check_appwrite(settings) == expected
