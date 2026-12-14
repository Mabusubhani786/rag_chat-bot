"""Shared request budgets for expensive authenticated operations."""

from hashlib import sha256
from typing import Literal, cast

from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry

from app.core.config import Settings
from app.core.errors import AppError

Operation = Literal["chat", "upload", "retry"]
RESERVE = """
local count = redis.call('GET', KEYS[1])
if not count then
    redis.call('SET', KEYS[1], 1, 'EX', ARGV[2])
    return 0
end
if tonumber(count) >= tonumber(ARGV[1]) then
    return math.max(1, redis.call('TTL', KEYS[1]))
end
redis.call('INCR', KEYS[1])
return 0
"""


class RateLimits:
    """Use atomic, expiring counters across API instances."""

    def __init__(self, settings: Settings) -> None:
        self.client: Redis = Redis.from_url(
            settings.redis_url.get_secret_value(),
            socket_connect_timeout=2,
            socket_timeout=2,
            retry=Retry(NoBackoff(), 0),
        )
        self.prefix = settings.redis_key_prefix
        self.window = settings.rate_window_seconds
        self.limits = {"chat": settings.chat_rate_limit, "upload": settings.upload_rate_limit, "retry": settings.retry_rate_limit}

    def close(self) -> None:
        self.client.close()

    def consume(self, owner_id: str, operation: Operation) -> None:
        digest = sha256(owner_id.encode()).hexdigest()
        try:
            wait = cast(int, self.client.eval(
                RESERVE, 1, f"{self.prefix}:quota:{operation}:{digest}", self.limits[operation], self.window
            ))
        except RedisError as error:
            raise AppError(503, "quota_unavailable", "Request limits are temporarily unavailable.", retry_after=2) from error
        if wait:
            raise AppError(429, "rate_limited", "Request limit reached. Try again shortly.", retry_after=wait)
