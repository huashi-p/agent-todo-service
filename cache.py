import logging
import os

import redis
from redis import asyncio as redis_async


logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

if REDIS_URL:
    async_redis = redis_async.Redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    sync_redis = redis.Redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
else:
    async_redis = redis_async.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    sync_redis = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )

TODOS_CACHE_KEY = "todos:all"


async def cache_get(key):
    try:
        return await async_redis.get(key)
    except redis.RedisError:
        logger.warning(
            "Redis read failed for key=%s",
            key,
            exc_info=True,
        )
        return None


async def cache_set(key, value, ttl=30):
    try:
        await async_redis.set(key, value, ex=ttl)
    except redis.RedisError:
        logger.warning(
            "Redis write failed for key=%s",
            key,
            exc_info=True,
        )
        return None


async def cache_clear(key):
    try:
        await async_redis.delete(key)
    except redis.RedisError:
        logger.warning(
            "Redis delete failed for key=%s",
            key,
            exc_info=True,
        )
        return None
    return None


def cache_get_sync(key):
    try:
        return sync_redis.get(key)
    except redis.RedisError:
        logger.warning(
            "Redis read failed for key=%s",
            key,
            exc_info=True,
        )
        return None


def cache_set_sync(key, value, ttl=30):
    try:
        sync_redis.set(key, value, ex=ttl)
    except redis.RedisError:
        logger.warning(
            "Redis write failed for key=%s",
            key,
            exc_info=True,
        )
        return None


def cache_clear_sync(key):
    try:
        sync_redis.delete(key)
    except redis.RedisError:
        logger.warning(
            "Redis delete failed for key=%s",
            key,
            exc_info=True,
        )
        return None
    return None
