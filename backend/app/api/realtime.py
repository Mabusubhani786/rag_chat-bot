"""Authenticated WebSocket hints for document status and inbox changes."""

import asyncio
from typing import cast

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from app.api.v1 import authenticate, workspace_for
from app.core.errors import AppError
from app.core.runtime import Runtime
from app.schemas import Actor, Job, now


def _authenticate(runtime: Runtime, token: str) -> Actor:
    actor = authenticate(runtime, token)
    if actor.clerk_access is not None and actor.clerk_access.token_expires_at <= now():
        raise AppError(401, "unauthorized", "The session has expired.")
    return actor


def _snapshot(runtime: Runtime, actor: Actor) -> tuple[str | None, str | None, int]:
    workspace = workspace_for(runtime)
    jobs = runtime.platform.list_records(Job, actor, limit=1)
    inbox = workspace.notifications(actor, limit=1)
    return jobs[0].id if jobs else None, inbox[0].id if inbox else None, workspace.unread_count(actor)


def realtime_router(max_connections: int) -> APIRouter:
    """Bind connection capacity to this API instance."""
    router = APIRouter(prefix="/api/v1")
    slots = asyncio.Semaphore(max_connections)

    @router.websocket("/events")
    async def events(socket: WebSocket) -> None:
        runtime = cast(Runtime, socket.app.state.runtime)
        if socket.headers.get("origin") not in runtime.settings.cors_origins:
            await socket.close(code=1008)
            return
        if slots.locked():
            await socket.close(code=1013)
            return
        async with slots:
            await socket.accept()
            try:
                token = await asyncio.wait_for(socket.receive_text(), timeout=5)
                actor = await run_in_threadpool(_authenticate, runtime, token)
                previous = await run_in_threadpool(_snapshot, runtime, actor)
                await socket.send_json({"type": "workspace.resync"})
                interval = runtime.settings.realtime_poll_seconds
                next_check = asyncio.get_running_loop().time() + interval
                while True:
                    remaining = next_check - asyncio.get_running_loop().time()
                    if actor.clerk_access is not None:
                        remaining = min(remaining, (actor.clerk_access.token_expires_at - now()).total_seconds())
                    if remaining > 0:
                        try:
                            incoming = await asyncio.wait_for(socket.receive_text(), timeout=remaining)
                        except TimeoutError:
                            pass
                        else:
                            # Clients have no subscription or mutation commands.
                            if incoming != "pong":
                                await socket.close(code=1008)
                                return
                            continue
                    verified = await run_in_threadpool(_authenticate, runtime, token)
                    if verified.id != actor.id:
                        await socket.close(code=1008)
                        return
                    current = await run_in_threadpool(_snapshot, runtime, actor)
                    if verified.clerk_access is not None and verified.clerk_access.token_expires_at <= now():
                        await socket.close(code=1008)
                        return
                    if current[0] != previous[0]:
                        await socket.send_json({"type": "documents.changed"})
                    if current[1:] != previous[1:]:
                        await socket.send_json({"type": "notifications.changed"})
                    previous = current
                    await socket.send_json({"type": "ping"})
                    next_check = asyncio.get_running_loop().time() + interval
            except WebSocketDisconnect:
                return
            except (TimeoutError, KeyError):
                await socket.close(code=1008)
            except AppError as error:
                await socket.close(code=1008 if error.status in (401, 403) else 1013)
            except Exception:
                await socket.close(code=1013)

    return router
