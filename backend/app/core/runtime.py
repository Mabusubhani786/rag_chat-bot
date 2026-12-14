"""Lifecycle management for the backend and worker dependencies."""

from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass

import httpx

from app.core.config import Settings
from app.modules.chat import Chat
from app.providers.appwrite import AppwritePlatform
from app.providers.contracts import Models, Originals, Platform
from app.providers.local import LocalModels, LocalPlatform
from app.providers.rate_limits import RateLimits
from app.schemas import Actor


@dataclass(frozen=True)
class Runtime:
    settings: Settings
    platform: Platform
    models: Models
    chat: Chat
    authenticate: Callable[[str], Actor]
    sync_profile: Callable[[Actor], None] | None
    limits: RateLimits | None = None


@contextmanager
def open_runtime(settings: Settings) -> Iterator[Runtime]:
    """Create process-local provider clients and release them on shutdown."""
    with ExitStack() as stack:
        platform: Platform
        models: Models = LocalModels()
        if settings.mode == "local":
            platform = LocalPlatform(settings)
        else:
            client = stack.enter_context(
                httpx.Client(
                    base_url=settings.appwrite_endpoint,
                    timeout=settings.provider_timeout,
                    limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
                    follow_redirects=False,
                    trust_env=False,
                )
            )
            platform = AppwritePlatform(settings, client)
        if settings.mode == "appwrite" or settings.model_provider == "vertex":
            from app.providers.vertex import VertexModels

            vertex = VertexModels(settings)
            stack.callback(vertex.close)
            models = vertex
        authenticate: Callable[[str], Actor] = platform.authenticate
        if settings.clerk_issuer:
            from app.providers.clerk import ClerkAuth

            authenticate = ClerkAuth(settings)
        sync_profile = None
        if settings.firebase_profiles_enabled:
            from firebase_admin import firestore

            from app.providers.firebase import open_firebase
            from app.providers.firebase_profiles import FirestoreProfiles

            firebase_app = stack.enter_context(open_firebase(settings))
            database = firestore.client(app=firebase_app)
            stack.callback(database.close)
            sync_profile = FirestoreProfiles(database, settings.provider_timeout).sync
            if settings.firebase_collections_enabled and isinstance(platform, LocalPlatform):
                from app.providers.firestore_platform import FirestorePlatform

                originals: Originals = platform
                if settings.originals_provider == "cloud":
                    from firebase_admin import storage

                    from app.providers.cloud_originals import CloudOriginals

                    originals = CloudOriginals(
                        storage.bucket(app=firebase_app), platform, settings.provider_timeout, settings.max_upload_bytes
                    )
                platform = FirestorePlatform(database, originals, settings.provider_timeout, authenticate)
        limits = None
        if settings.redis_url.get_secret_value():
            limits = RateLimits(settings)
            stack.callback(limits.close)
        yield Runtime(settings, platform, models, Chat(platform, models, settings, limits), authenticate, sync_profile, limits)
