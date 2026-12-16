"""Shared Redis connection pool for full-resolution and Trace data."""
import os

import redis
from dotenv import load_dotenv

load_dotenv()
redis_client = redis.Redis(
    host=os.getenv("redis_host", "redis"), port=int(os.getenv("redis_port", "6379")),
    socket_connect_timeout=3, socket_timeout=5,
)


def publish_redis_message(channel, message):
    key = f"{channel}_history"
    with redis_client.pipeline() as pipe:
        pipe.rpush(key, message)
        pipe.expire(key, 1800)
        pipe.publish(channel, message)
        pipe.execute()


def store_redis_message(channel, message):
    redis_client.rpush(channel, message)
