"""Project verified Clerk identity and session metadata into Firestore."""

from datetime import datetime

from firebase_admin import firestore
from google.api_core.exceptions import GoogleAPIError
from google.cloud.firestore_v1 import Client, Transaction

from app.core.errors import AppError
from app.schemas import Actor, ClerkAccess


class FirestoreProfiles:
    def __init__(self, client: Client, timeout: float) -> None:
        self.client = client
        self.timeout = timeout

    def sync(self, actor: Actor) -> None:
        access = actor.clerk_access
        if access is None:
            raise AppError(401, "unauthorized", "A verified Clerk session is required.")
        try:
            firestore.transactional(self.write_identity)(self.client.transaction(max_attempts=3), actor.id, access)
        except (GoogleAPIError, ValueError) as error:
            raise AppError(503, "profile_unavailable", "Your workspace profile is temporarily unavailable.") from error

    def write_identity(self, transaction: Transaction, owner_id: str, access: ClerkAccess) -> None:
        profile = self.client.collection("profiles").document(owner_id)
        session = profile.collection("clerk_sessions").document(access.session_key)
        profile_snapshot = profile.get(transaction=transaction, timeout=self.timeout)
        session_snapshot = session.get(transaction=transaction, timeout=self.timeout)

        if not profile_snapshot.exists:
            transaction.create(
                profile,
                {
                    "owner_id": owner_id,
                    "identity_provider": "clerk",
                    "created_at": firestore.SERVER_TIMESTAMP,
                    "updated_at": firestore.SERVER_TIMESTAMP,
                },
            )

        saved = session_snapshot.to_dict() or {}
        previous_issued_at = saved.get("token_issued_at")
        if isinstance(previous_issued_at, datetime) and previous_issued_at >= access.token_issued_at:
            return

        transaction.set(
            session,
            {
                "owner_id": owner_id,
                "authorized_party": access.authorized_party,
                "token_issued_at": access.token_issued_at,
                "token_expires_at": access.token_expires_at,
                "updated_at": firestore.SERVER_TIMESTAMP,
            },
        )
