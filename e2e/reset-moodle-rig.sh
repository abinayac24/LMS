#!/bin/bash
# Resets the THROWAWAY browser-acceptance rig (database lms_browser only; the seed scripts refuse anything else) and
# reseeds it: two synthetic institutions, two APPROVED synthetic Moodle-origin packages, one UNAPPROVED copy and one
# enrolled student. Starts the rig backend and worker. Usage: SCRATCH=<writable dir> bash e2e/reset-moodle-rig.sh
set -u
export MSYS_NO_PATHCONV=1
. "$(dirname "$0")/rig/rig-env.sh"
docker rm -f lmsbr-backend lmsbr-worker >/dev/null 2>&1
rm -rf "$SP/browser-datasets"/*
docker exec agnohire-lms-postgres-1 psql -U postgres -d lms_browser -q \
  -c "DROP SCHEMA public CASCADE" -c "CREATE SCHEMA public" -c "GRANT ALL ON SCHEMA public TO lms_owner" \
  -c "GRANT USAGE ON SCHEMA public TO lms_app" >/dev/null 2>&1
docker exec agnohire-lms-redis-1 redis-cli -n 14 FLUSHDB >/dev/null
# RIG_SKIP_0024=1 leaves the rig like the live database (migration 0024 absent) to check the 503 screen state.
APPLY_0024="python /srv/rig/apply_0024.py >/dev/null;"; [ -n "${RIG_SKIP_0024:-}" ] && APPLY_0024="alembic downgrade 0023 >/dev/null 2>&1;"  # 0024 now ships in alembic/versions, so "upgrade head" applies it: step back to 0023 on this THROWAWAY database
docker run --rm "${RIG[@]}" -w /srv agnohire-lms-backend sh -c \
  "alembic upgrade head >/dev/null 2>&1; $APPLY_0024 python -m app.scripts.sync_system_roles >/dev/null; python /srv/rig/seed_browser.py | tail -1"
docker run -d --name lmsbr-backend --label com.agnohire.lms-browser=1 -p 127.0.0.1:8100:8000 "${RIG[@]}" -w /srv \
  agnohire-lms-backend uvicorn app.main:app --host 0.0.0.0 --port 8000 >/dev/null
docker run -d --name lmsbr-worker --label com.agnohire.lms-browser=1 "${RIG[@]}" -w /srv \
  agnohire-lms-backend arq app.workers.settings.WorkerSettings >/dev/null
for i in $(seq 1 40); do curl -s -m 3 -H "X-Tenant-Slug: synthetic-uni" http://127.0.0.1:8100/api/v1/health | grep -q ok && break; sleep 2; done
docker run --rm "${RIG[@]}" -w /srv agnohire-lms-backend python /srv/rig/seed_students.py | tail -1
docker run --rm "${RIG[@]}" -w /srv -e PYTHONPATH=/srv agnohire-lms-backend python /srv/rig/seed_platform_reviewer.py | tail -1
echo RIG-READY
