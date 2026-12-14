import os

import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CACHE_TTL_SECONDS = 3600  
cache = redis.Redis.from_url(REDIS_URL, decode_responses=True)