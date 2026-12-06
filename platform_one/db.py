"""MySQL access: a small connection pool and a few helpers.

Connections run in autocommit mode. Multi-step changes use `transaction()`,
which commits on success and rolls back on any error.
"""
import time
from contextlib import contextmanager

from mysql.connector import errors, pooling

_pool = None


def init_pool(cfg):
    global _pool
    _pool = pooling.MySQLConnectionPool(
        pool_name="platform_one",
        pool_size=cfg["DB_POOL_SIZE"],
        host=cfg["DB_HOST"],
        port=cfg["DB_PORT"],
        user=cfg["DB_USER"],
        password=cfg["DB_PASSWORD"],
        database=cfg["DB_NAME"],
        charset="utf8mb4",
        autocommit=True,
    )


def _get_connection(wait_seconds=10):
    """Take a pooled connection, waiting briefly if every one is busy."""
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            return _pool.get_connection()
        except errors.PoolError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.05)


@contextmanager
def connect():
    conn = _get_connection()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def cursor():
    """A dictionary cursor on a pooled connection (autocommit)."""
    with connect() as conn:
        cur = conn.cursor(dictionary=True)
        try:
            yield cur
        finally:
            cur.close()


@contextmanager
def transaction():
    """A dictionary cursor inside one transaction."""
    with connect() as conn:
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)
        try:
            yield cur
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()


def query(sql, params=None, one=False):
    with cursor() as cur:
        cur.execute(sql, params or ())
        rows = cur.fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=None):
    """Run one INSERT/UPDATE/DELETE. Returns (last_insert_id, rows_affected)."""
    with cursor() as cur:
        cur.execute(sql, params or ())
        return cur.lastrowid, cur.rowcount
