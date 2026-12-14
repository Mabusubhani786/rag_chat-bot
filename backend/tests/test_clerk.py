"""Verify Clerk sessions through the same API boundary as document requests."""

from pathlib import Path
from time import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.core.config import Settings
from app.main import create_app
from app.providers.local import LocalPlatform
from app.schemas import Actor, UserProfile

jwt = pytest.importorskip("jwt")
serialization = pytest.importorskip("cryptography.hazmat.primitives.serialization")
rsa = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.rsa")

ISSUER = "https://example.clerk.accounts.dev"
ORIGIN = "http://localhost:3000"


def test_clerk_sessions_and_owner_isolation(tmp_path: Path) -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    settings = Settings(
        _env_file=None,
        local_db=tmp_path / "clerk.sqlite3",
        clerk_issuer=ISSUER,
        clerk_jwt_key=public_key.decode(),
        cors_origins=[ORIGIN],
    )
    issued = int(time())
    claims = {
        "iss": ISSUER,
        "sub": "user_alice",
        "sid": "sess_test",
        "azp": ORIGIN,
        "exp": issued + 60,
        "nbf": issued - 1,
        "iat": issued,
    }

    def bearer(**changes: str | int) -> dict[str, str]:
        token = jwt.encode(claims | changes, key, algorithm="RS256")
        return {"Authorization": f"Bearer {token}"}

    with TestClient(create_app(settings)) as client:
        alice = bearer()
        bob = bearer(sub="user_bob")
        assert client.get("/api/v1/me", headers=alice).json() == {"id": "user_alice"}
        assert client.get("/api/v1/me", headers=bob).json() == {"id": "user_bob"}
        storage = LocalPlatform(settings)
        alice_actor = Actor(id="user_alice", token="")
        bob_actor = Actor(id="user_bob", token="")
        profile = storage.get(UserProfile, alice_actor, alice_actor.id)
        assert profile is not None
        assert profile.owner_id == alice_actor.id
        assert storage.get(UserProfile, bob_actor, alice_actor.id) is None
        assert client.get("/api/v1/me", headers=alice).status_code == 200
        assert storage.get(UserProfile, alice_actor, alice_actor.id) == profile

        conversation = client.post("/api/v1/conversations", json={"title": "Private"}, headers=alice)
        assert conversation.status_code == 201
        path = f"/api/v1/conversations/{conversation.json()['id']}"
        assert client.get(path, headers=alice).status_code == 200
        assert client.get(path, headers=bob).status_code == 404
        turn = client.post(f"{path}/turns", json={"question": "What do my documents say?"}, headers=alice)
        assert "event: answer.completed" in turn.text
        history = client.get(f"{path}/messages", headers=alice).json()
        assert len(history) == 1
        assert history[0]["question"] == "What do my documents say?"
        assert client.get("/api/v1/conversations", headers=alice).json() == [conversation.json()]
        assert client.get("/api/v1/conversations", headers=bob).json() == []
        assert client.get(f"{path}/messages", headers=bob).status_code == 404

        for headers in (
            bearer(azp="https://other.example"),
            bearer(iss="https://other.clerk.accounts.dev"),
            bearer(exp=issued - 60),
            bearer(nbf=issued + 60),
            bearer(sts="pending"),
            {"Authorization": "Bearer development-token"},
            {"Authorization": f"Bearer {jwt.encode(claims, 'wrong-secret-' * 10, algorithm='HS256')}"},
        ):
            assert client.get("/api/v1/me", headers=headers).status_code == 401

        expires_soon = bearer(exp=int(time()) + 2)["Authorization"].split(" ", 1)[1]
        with client.websocket_connect("/api/v1/events", headers={"Origin": ORIGIN}) as socket:
            socket.send_text(expires_soon)
            assert socket.receive_json() == {"type": "workspace.resync"}
            with pytest.raises(WebSocketDisconnect) as closed:
                while True:
                    socket.receive_json()
            assert closed.value.code == 1008

    with TestClient(create_app(settings)) as restarted:
        renewed = bearer(sid="sess_renewed")
        assert restarted.get("/api/v1/conversations", headers=renewed).json() == [conversation.json()]
        assert restarted.get(f"{path}/messages", headers=renewed).json() == history
