#!/usr/bin/env bash
# Repeatable worker end-to-end verification (Dataset Setup + content import through a REAL ARQ worker).
#
#   bash infra/test/run-worker-e2e.sh            # runs the five worker E2E tests
#   bash infra/test/run-worker-e2e.sh -k revoc   # extra arguments go to pytest
#
# What it does, and only this:
#   1. makes sure the compose Postgres is running (the isolated database ``lms_test`` lives there; the test
#      suite rebuilds it from the migrations and refuses any other database name);
#   2. starts a DEDICATED Redis container and a DEDICATED storage volume, both named with a unique run id and
#      labelled ``com.agnohire.lms-e2e=<run id>``;
#   3. starts a DEDICATED worker from the project's own image and ``app.workers.settings.WorkerSettings``. It idles
#      until the revocation test writes a marker file, so that test can prove the worker re-checks governance for a
#      job that was queued BEFORE the revocation;
#   4. checks the worker's effective DATABASE_URL / REDIS_URL and aborts if either is not the isolated target;
#   5. runs pytest with IMPORT_E2E_WORKER=1 (set ONLY for that pytest container, never exported to the worker,
#      the live backend or your shell);
#   6. on exit (success, failure or Ctrl-C) removes exactly the containers and the volume carrying this run's label.
#
# It never touches the live database ``lms``, the live Redis (db 0 of the compose ``redis`` service), the live
# ``lms_files`` volume, or any container/volume it did not create. No migration is run against live.
set -euo pipefail
export MSYS_NO_PATHCONV=1   # Git Bash on Windows: keep /tmp/... container paths intact

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE/../.."
if pwd -W >/dev/null 2>&1; then ROOT="$(pwd -W)"; else ROOT="$(pwd)"; fi   # Git Bash needs the Windows form for docker -v

RUN_ID="$(date +%Y%m%d%H%M%S)-$$"
LABEL="com.agnohire.lms-e2e=$RUN_ID"
REDIS_NAME="lms-e2e-redis-$RUN_ID"
WORKER_NAME="lms-e2e-worker-$RUN_ID"
VOLUME="lms-e2e-storage-$RUN_ID"
STORAGE=/tmp/lms-test-storage
DB_APP="postgresql+asyncpg://lms_app:lms_app_dev_password@postgres:5432/lms_test"
DB_OWNER="postgresql+asyncpg://lms_owner:lms_owner_dev_password@postgres:5432/lms_test"
REDIS_URL="redis://$REDIS_NAME:6379/15"

cleanup() {
  local rc=$?
  echo "== cleanup (run $RUN_ID)"
  # only objects carrying THIS run's label / exact name
  local ids
  ids="$(docker ps -aq --filter "label=$LABEL" || true)"
  [ -n "$ids" ] && docker rm -f $ids >/dev/null 2>&1 || true
  docker volume rm "$VOLUME" >/dev/null 2>&1 || true
  exit $rc
}
trap cleanup EXIT INT TERM

echo "== run $RUN_ID: isolated database lms_test, dedicated redis/worker/storage"
docker compose up -d --wait postgres >/dev/null
NETWORK="$(docker inspect "$(docker compose ps -q postgres)" --format '{{range $k, $v := .NetworkSettings.Networks}}{{$k}}{{end}}' | head -n1)"

docker volume create --label "$LABEL" "$VOLUME" >/dev/null
docker run -d --name "$REDIS_NAME" --label "$LABEL" --network "$NETWORK" redis:7-alpine >/dev/null

COMMON_ENV=(-e PYTHONDONTWRITEBYTECODE=1 -e ENV=test -e COOKIE_SECURE=false
  -e "STORAGE_LOCAL_ROOT=$STORAGE" -e SMTP_HOST= -e "DATABASE_URL=$DB_APP"
  -e "MIGRATION_DATABASE_URL=$DB_OWNER" -e "REDIS_URL=$REDIS_URL")

# worker: idle until the marker exists, then the project's real WorkerSettings
docker compose run -d --no-deps --name "$WORKER_NAME" --label "$LABEL" \
  -v "$ROOT/backend/app:/srv/app:ro" -v "$VOLUME:$STORAGE" "${COMMON_ENV[@]}" backend \
  sh -c "until [ -f $STORAGE/revoked.marker ]; do sleep 1; done; exec arq app.workers.settings.WorkerSettings" >/dev/null

# safety: the worker must point at the isolated targets and nothing else
W_DB="$(docker exec "$WORKER_NAME" printenv DATABASE_URL)"
W_REDIS="$(docker exec "$WORKER_NAME" printenv REDIS_URL)"
case "$W_DB" in */lms_test) ;; *) echo "ABORT: worker database is not lms_test"; exit 90 ;; esac
[ "$W_REDIS" = "$REDIS_URL" ] || { echo "ABORT: worker redis is not the dedicated instance"; exit 91; }

echo "== running the worker E2E tests"
docker compose run --rm --no-deps -T --label "$LABEL" \
  -v "$ROOT/backend/app:/srv/app:ro" -v "$ROOT/backend/tests:/srv/tests:ro" \
  -v "$ROOT/backend/alembic:/srv/alembic:ro" -v "$ROOT/datasets/tools:/srv/datasets_tools:ro" \
  -e CONVERTER_TOOLS_DIR=/srv/datasets_tools -v "$VOLUME:$STORAGE" "${COMMON_ENV[@]}" \
  -e RUN_DB_TESTS=1 -e IMPORT_E2E_WORKER=1 backend \
  pytest -v -rs -p no:cacheprovider --tb=short -p no:logging \
  tests/integration/test_dataset_worker_e2e.py tests/integration/test_lms_import_worker_e2e.py "$@"
