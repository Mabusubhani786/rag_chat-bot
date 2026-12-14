"""Profile and access metadata projection from verified Clerk claims."""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest

from app.schemas import ClerkAccess

pytest.importorskip("firebase_admin")

from app.providers.firebase_profiles import FirestoreProfiles  # noqa: E402


def test_profile_and_session_writes_are_idempotent() -> None:
    client = Mock()
    transaction = Mock()
    profile = client.collection.return_value.document.return_value
    session = profile.collection.return_value.document.return_value
    profile.get.return_value.exists = False
    session.get.return_value.to_dict.return_value = None
    issued = datetime(2026, 12, 14, tzinfo=UTC)
    access = ClerkAccess(
        session_key="a" * 64,
        authorized_party="http://localhost:3000",
        token_issued_at=issued,
        token_expires_at=issued + timedelta(minutes=1),
    )
    profiles = FirestoreProfiles(client, timeout=5)

    profiles.write_identity(transaction, "user_test", access)

    client.collection.assert_called_once_with("profiles")
    client.collection.return_value.document.assert_called_once_with("user_test")
    profile.collection.assert_called_once_with("clerk_sessions")
    profile.collection.return_value.document.assert_called_once_with(access.session_key)
    assert transaction.create.call_args.args[1]["owner_id"] == "user_test"
    assert transaction.set.call_args.args[0] is session
    session_fields = transaction.set.call_args.args[1]
    assert session_fields.keys() == {
        "owner_id", "authorized_party", "token_issued_at", "token_expires_at", "updated_at"
    }
    assert session_fields["token_expires_at"] == access.token_expires_at

    profile.get.return_value.exists = True
    session.get.return_value.to_dict.return_value = {"token_issued_at": issued}
    profiles.write_identity(transaction, "user_test", access)
    transaction.create.assert_called_once()
    transaction.set.assert_called_once()
