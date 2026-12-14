"""Lifecycle management for the backend and worker dependencies."""

from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass

import httpx

from app.core.config import Settings
from app.modules.chat import Chat
from app.providers.appwrite import AppwritePlatform
from app.providers.contracts import Models, Platform
from app.providers.local import LocalModels, LocalPlatform
from app.schemas import Actor


@dataclass(frozen=True)
class Runtime:
    settings: Settings
    platform: Platform
    models: Models
    chat: Chat
    authenticate: Callable[[str], Actor]


@contextmanager
def open_runtime(settings: Settings) -> Iterator[Runtime]:
    """Create process-local provider clients and release them on shutdown."""
    with ExitStack() as stack:
        platform: Platform
        models: Models
        if settings.mode == "local":
            platform = LocalPlatform(settings)
            models = LocalModels()
        else:
            from app.providers.vertex import VertexModels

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
            vertex = VertexModels(settings)
            stack.callback(vertex.close)
            models = vertex
        authenticate: Callable[[str], Actor] = platform.authenticate
        if settings.clerk_issuer:
            from app.providers.clerk import ClerkAuth

            authenticate = ClerkAuth(settings)
        yield Runtime(settings, platform, models, Chat(platform, models, settings), authenticate)
