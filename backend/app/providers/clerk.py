"""Verify Clerk session tokens for the FastAPI bearer authentication boundary."""

import re
from datetime import UTC, datetime
from hashlib import sha256

import jwt
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key

from app.core.config import Settings
from app.core.errors import AppError
from app.schemas import Actor, ClerkAccess


class ClerkAuth:
    def __init__(self, settings: Settings) -> None:
        key = load_pem_public_key(settings.clerk_jwt_key.replace("\\n", "\n").encode())
        if not isinstance(key, RSAPublicKey) or key.key_size < 2048:
            raise ValueError("RAG_CLERK_JWT_KEY must be a PEM-encoded RSA public key of at least 2048 bits.")
        self.key = key
        self.issuer = settings.clerk_issuer
        self.origins = frozenset(settings.cors_origins)

    def __call__(self, token: str) -> Actor:
        try:
            claims = jwt.decode(
                token,
                self.key,
                algorithms=["RS256"],
                issuer=self.issuer,
                options={"require": ["exp", "nbf", "iat", "iss", "sub", "sid", "azp"]},
                leeway=5,
            )
            subject = claims["sub"]
            party = claims["azp"]
            session = claims["sid"]
            if (
                isinstance(subject, str)
                and re.fullmatch(r"user_[A-Za-z0-9]{1,31}", subject)
                and isinstance(session, str)
                and session.startswith("sess_")
                and isinstance(party, str)
                and party in self.origins
                and claims.get("sts", "active") == "active"
            ):
                access = ClerkAccess(
                    session_key=sha256(session.encode()).hexdigest(),
                    authorized_party=party,
                    token_issued_at=datetime.fromtimestamp(int(claims["iat"]), UTC),
                    token_expires_at=datetime.fromtimestamp(int(claims["exp"]), UTC),
                )
                return Actor(id=subject, token="", clerk_access=access)
        except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError, OSError):
            pass
        raise AppError(401, "unauthorized", "Invalid or expired Clerk session.")
