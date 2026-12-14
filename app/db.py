import os

from psycopg_pool import ConnectionPool

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://shortener:shortener@localhost:5432/shortener",
)

pool = ConnectionPool(conninfo=DATABASE_URL, min_size=1, max_size=10, open=False)