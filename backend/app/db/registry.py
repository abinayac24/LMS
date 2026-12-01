"""Imports every model module so ``Base.metadata`` is complete (used by Alembic)."""

from app.modules.audit import models as audit_models  # noqa: F401
from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.institution import models as institution_models  # noqa: F401
from app.modules.outbox import models as outbox_models  # noqa: F401
from app.modules.people import models as people_models  # noqa: F401
from app.modules.platform import models as platform_models  # noqa: F401
from app.modules.tenants import models as tenant_models  # noqa: F401
