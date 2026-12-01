"""READ-ONLY go-live check: is this database a clean, customer-ready install?

    python -m app.scripts.check_clean_install

Changes nothing. Lists every institution with the number of records in each customer-managed table
and fails (exit code 1) when it finds the development demo tenant or demo accounts. Run it against
the NEW production database before handing it to a customer; it must report a clean install.
"""

import asyncio
import sys

from sqlalchemy import text

from app.core.config import get_settings
from app.db.tenant_context import bind_tenant
from app.scripts._db import owner_engine, owner_session_factory

DEMO_SLUGS = {"demo"}
DEMO_EMAIL_SUFFIX = "@demo.edu"
# Customer-managed tables: they must only ever contain what the customer created.
TABLES = (
    "campuses",
    "departments",
    "qualifications",
    "programs",
    "academic_years",
    "semesters",
    "batches",
    "sections",
    "calendar_events",
    "student_profiles",
    "faculty_profiles",
    "institution_settings",
)


async def main() -> int:
    problems: list[str] = []
    engine = owner_engine(get_settings())
    try:
        factory = owner_session_factory(engine)
        async with factory() as session:
            tenants = (
                await session.execute(
                    text("SELECT id, slug, name, status FROM tenants ORDER BY slug")
                )
            ).all()
            admins = (
                await session.execute(text("SELECT count(*) FROM platform_admins"))
            ).scalar_one()
        print(f"{len(tenants)} institution(s), {admins} platform administrator(s)")
        if admins == 0:
            print(
                "  note: no platform administrator yet (python -m app.scripts.create_platform_admin)"
            )
        for tenant_id, slug, name, status in tenants:
            async with factory() as session:
                await bind_tenant(session, tenant_id)
                counts = {
                    t: (await session.execute(text(f"SELECT count(*) FROM {t}"))).scalar_one()  # noqa: S608
                    for t in TABLES
                }
                custom_roles = (
                    await session.execute(text("SELECT count(*) FROM roles WHERE NOT is_system"))
                ).scalar_one()
                demo_users = (
                    await session.execute(
                        text("SELECT count(*) FROM users WHERE email LIKE :p"),
                        {"p": f"%{DEMO_EMAIL_SUFFIX}"},
                    )
                ).scalar_one()
            filled = {t: n for t, n in counts.items() if n}
            print(
                f"- {name} ({slug}, {status}): custom roles {custom_roles}; data {filled or 'none'}"
            )
            if slug in DEMO_SLUGS:
                problems.append(f"demo institution '{slug}' exists")
            if demo_users:
                problems.append(f"{demo_users} demo account(s) in '{slug}'")
    finally:
        await engine.dispose()
    if problems:
        print("\nNOT CLEAN:\n  " + "\n  ".join(problems))
        return 1
    print(
        "\nOK: no demo institution or demo accounts. (Customer data above is the customer's own.)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
