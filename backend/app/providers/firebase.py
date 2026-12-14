"""Firebase Admin initialization and Cloud Storage access."""

import sys
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

import firebase_admin
from firebase_admin import credentials, storage
from google.cloud.storage import Bucket

from app.core.config import BACKEND_ROOT, Settings


@contextmanager
def open_bucket(settings: Settings) -> Iterator[Bucket]:
    """Open the configured private bucket with a process-local Firebase app."""
    if not settings.firebase_project_id or not settings.firebase_storage_bucket:
        raise ValueError("Set RAG_FIREBASE_PROJECT_ID and RAG_FIREBASE_STORAGE_BUCKET.")
    if "/" in settings.firebase_storage_bucket:
        raise ValueError("Use the bucket name without a gs:// prefix or object path.")

    credential: credentials.Base = credentials.ApplicationDefault()
    if settings.firebase_credentials_file is not None:
        certificate_path = BACKEND_ROOT / settings.firebase_credentials_file
        certificate = credentials.Certificate(str(certificate_path))
        if certificate.project_id != settings.firebase_project_id:
            raise ValueError("The Firebase credential belongs to a different project.")
        credential = certificate

    app = firebase_admin.initialize_app(
        credential,
        {"projectId": settings.firebase_project_id, "storageBucket": settings.firebase_storage_bucket},
        name=f"rag-storage-{uuid4().hex}",
    )
    try:
        yield storage.bucket(app=app)
    finally:
        firebase_admin.delete_app(app)


def main() -> int:
    """Verify that the service account can read the configured bucket metadata."""
    try:
        settings = Settings()
        with open_bucket(settings) as bucket:
            bucket.reload(timeout=settings.provider_timeout, retry=None)
            print(f"Firebase Storage connected to gs://{bucket.name} ({bucket.location}).")
    except Exception as error:
        print(f"Firebase Storage check failed ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
