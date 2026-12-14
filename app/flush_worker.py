import time

from app.cache import cache
from app.db import pool

FLUSH_EVERY_SECONDS = 5


def flush_once() -> int:
    """Move click counts from Redis into Postgres. Returns how many links were updated."""
    updated = 0
    with pool.connection() as conn:
        for key in cache.scan_iter(match="clicks:*"):
            count = cache.getdel(key)           
            if not count:
                continue
            code = key.split(":", 1)[1]
            conn.execute(
                "UPDATE links SET clicks = clicks + %s WHERE code = %s",
                (int(count), code),
            )
            updated += 1
    return updated


if __name__ == "__main__":
    pool.open()
    print(f"Flush worker started (every {FLUSH_EVERY_SECONDS}s)")
    while True:
        n = flush_once()
        if n:
            print(f"Flushed clicks for {n} link(s)")
        time.sleep(FLUSH_EVERY_SECONDS)