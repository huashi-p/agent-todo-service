import asyncio
import logging

import redis

import cache


class FakeAsyncRedis:
    def __init__(self):
        self.values = {}
        self.deleted = []

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value, ex=None):
        self.values[key] = value
        return True

    async def delete(self, key):
        self.deleted.append(key)
        self.values.pop(key, None)
        return 1


def test_async_cache_round_trip(monkeypatch):
    fake = FakeAsyncRedis()
    monkeypatch.setattr(cache, "async_redis", fake)

    async def scenario():
        await cache.cache_set("key", "value", ttl=10)
        assert await cache.cache_get("key") == "value"
        await cache.cache_clear("key")
        assert await cache.cache_get("key") is None

    asyncio.run(scenario())
    assert fake.deleted == ["key"]


def test_async_cache_logs_redis_error(
    monkeypatch,
    caplog,
):
    class BrokenRedis:
        async def get(self, key):
            raise redis.RedisError("offline")

    monkeypatch.setattr(
        cache,
        "async_redis",
        BrokenRedis(),
    )

    with caplog.at_level(logging.WARNING):
        result = asyncio.run(cache.cache_get("key"))

    assert result is None
    assert "Redis read failed" in caplog.text
