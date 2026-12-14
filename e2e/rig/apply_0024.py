"""Apply the PROPOSED migration 0024 (moodle_submissions) to the THROWAWAY database lms_browser only.

Refuses any other database. Idempotent (skips when the table exists). Never run it against the live `lms` database;
that decision belongs to the owner after review.
"""
import asyncio
import importlib.util
import os
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

url = os.environ["MIGRATION_DATABASE_URL"]
assert make_url(url).database == "lms_browser", "refusing: not the throwaway database"
PROPOSED = Path("/srv/alembic/proposed/0024_moodle_submissions.py")


def apply(sync_conn):
    spec = importlib.util.spec_from_file_location("proposed_0024", PROPOSED)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with Operations.context(MigrationContext.configure(sync_conn)):
        module.upgrade()


async def main():
    engine = create_async_engine(url)
    async with engine.begin() as conn:
        present = (await conn.execute(text("SELECT to_regclass('public.moodle_submissions') IS NOT NULL"))).scalar_one()
        if present:
            print("0024 already present in lms_browser")
        else:
            await conn.run_sync(apply)
            print("0024 applied to lms_browser")
    await engine.dispose()


asyncio.run(main())
