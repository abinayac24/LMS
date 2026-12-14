#!/bin/bash
# Docker arguments of the THROWAWAY browser-acceptance rig. Sourced by reset-moodle-rig.sh.
# Needs SCRATCH: a writable folder for the rig's dataset directory (outside the repository).
# Uses the existing dev Postgres/Redis containers but ONLY the separate database lms_browser and Redis db 14.
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -W 2>/dev/null || pwd)"
SP="${SCRATCH:?set SCRATCH to a writable scratch folder}"
mkdir -p "$SP/browser-datasets"
RIG=(--network agnohire-lms_default
 -e ENV=development -e COOKIE_SECURE=false
 -e DATABASE_URL=postgresql+asyncpg://lms_app:lms_app_dev_password@postgres:5432/lms_browser
 -e MIGRATION_DATABASE_URL=postgresql+asyncpg://lms_owner:lms_owner_dev_password@postgres:5432/lms_browser
 -e REDIS_URL=redis://redis:6379/14 -e DEV_TENANT_HEADER_ENABLED=true -e MALWARE_SCANNER=clamd -e MOODLE_UPLOAD_MODE="${MOODLE_UPLOAD_MODE:-disabled}" -e MALWARE_CLAMD_HOST=clamav -e SMTP_HOST=
 -e JWT_ACCESS_SECRET=browser-rig-access-secret-min-32-chars-xx -e JWT_REFRESH_SECRET=browser-rig-refresh-secret-min-32-chars-x
 -e DEFAULT_DATASET_DIR=/srv/browser-datasets -e CONVERTER_TOOLS_DIR=/srv/datasets_tools
 -v "$SP/browser-datasets:/srv/browser-datasets" -v "$R/backend/app:/srv/app:ro" -v "$R/backend/tests:/srv/tests:ro"
 -v "$R/backend/alembic:/srv/alembic:ro" -v "$R/datasets/tools:/srv/datasets_tools:ro" -v "$R/e2e/rig:/srv/rig:ro"
 -v lms_browser_files:/srv/var/storage)
