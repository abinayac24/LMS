"""Read-only check: what would ``DATASET_CLASSIFICATION_STRICT=true`` do to the catalogue right now?

    docker compose exec backend python -m app.scripts.check_strict_readiness

It evaluates every catalogue package TWICE against the live trusted store (strict off, strict on) and prints
both verdicts. It writes nothing, never enables strict mode and never changes the running service. Exit code 0
means switching strict mode on would not block any package that is importable today; exit code 1 lists the
packages that would become blocked (pin them first with ``register_native_datasets``).
"""

import asyncio
import sys

from app.core.config import get_settings
from app.modules.lms.services import dataset_catalog as catalog


async def main() -> int:
    base = get_settings()
    off = {
        e.key: e
        for e in await catalog.alist_all(
            base.model_copy(update={"dataset_classification_strict": False})
        )
    }
    on = {
        e.key: e
        for e in await catalog.alist_all(
            base.model_copy(update={"dataset_classification_strict": True})
        )
    }
    print(
        f"configured value of DATASET_CLASSIFICATION_STRICT: {base.dataset_classification_strict}"
    )
    would_block = []
    for key in sorted(off):
        before, after = off[key], on[key]
        kind = "external" if (before.governance or {}).get("required") else "native"
        codes = (
            ",".join(
                p if isinstance(p, str) else str(getattr(p, "code", p)) for p in after.problems
            )
            or "-"
        )
        print(
            f"{key:28} {kind:8} importable now={before.import_ready!s:5} with strict={after.import_ready!s:5} problems={codes}"
        )
        if before.import_ready and not after.import_ready:
            would_block.append(key)
    if would_block:
        print("WOULD BECOME BLOCKED:", ", ".join(would_block))
        return 1
    print("OK: strict mode would not block any package that is importable today.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
