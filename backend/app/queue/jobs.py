"""Enqueue ARQ jobs from the API process.

The pool is created lazily on first use and kept on ``app.state.arq`` (closed by the lifespan in
``main.py`` when present). Jobs are plain function names registered in
``app.workers.settings.WorkerSettings``; arguments must be JSON-friendly strings.
"""

from typing import Any

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings


async def get_pool(app: Any) -> ArqRedis:
    pool: ArqRedis | None = getattr(app.state, "arq", None)
    if pool is None:
        pool = await create_pool(RedisSettings.from_dsn(app.state.settings.redis_url))
        app.state.arq = pool
    return pool


async def enqueue(app: Any, function: str, *args: str, job_id: str) -> bool:
    """Queue ``function(*args)``. Returns False when a job with the same ``job_id`` already exists
    (ARQ de-duplicates by id), which callers treat as "already queued"."""
    pool = await get_pool(app)
    job = await pool.enqueue_job(function, *args, _job_id=job_id)
    return job is not None
