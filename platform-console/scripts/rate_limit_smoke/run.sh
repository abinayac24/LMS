# Rate-limit smoke test (Phase 8b-5). Needs only Docker. Starts a THROWAWAY Redis (no password needed, not
# published to the host, nothing on disk) and runs, against that real Redis: the console's sliding-window
# limiter, its payment velocity guard, the outage fallbacks, and the LMS limiter sharing state with the console's.
# Run:  bash platform-console/scripts/rate_limit_smoke/run.sh      (expects two "ALL PASSED" lines)
set -u
export MSYS_NO_PATHCONV=1
HERE="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"
ROOT="$(cd "$HERE/../../.." && pwd -W 2>/dev/null || (cd "$HERE/../../.." && pwd))"
NET=scratch-rl-net; RD=scratch-rl-redis; VOL=scratch-rl-shared
cleanup(){ docker rm -f $RD >/dev/null 2>&1; docker network rm $NET >/dev/null 2>&1; docker volume rm $VOL >/dev/null 2>&1; }
trap cleanup EXIT; cleanup
docker network create $NET >/dev/null; docker volume create $VOL >/dev/null
docker run -d --name $RD --network $NET redis:7-alpine >/dev/null
for i in $(seq 1 30); do docker exec $RD redis-cli ping 2>/dev/null | grep -q PONG && break; sleep 1; done
echo "== console side"
CON=$(docker run --rm --network $NET -v $VOL:/shared -v "$ROOT/platform-console/backend:/app" -v "$HERE:/smoke:ro" -w /app \
  -e PYTHONPATH=/app -e AGNOHIRE_ENVIRONMENT=test -e AGNOHIRE_DATABASE_URL=postgresql+psycopg://u:p@localhost:1/x \
  -e AGNOHIRE_REDIS_URL=redis://$RD:6379/0 platform-console-backend:latest python /smoke/console_side.py 2>&1)
echo "$CON" | grep -v SCRIPT_SHA
echo "== LMS side"
LMS=$(docker run --rm --network $NET -v $VOL:/shared -v "$ROOT/backend:/srv" -v "$HERE:/smoke:ro" -w /srv \
  -e PYTHONPATH=/srv -e ENV=test -e DATABASE_URL=postgresql+asyncpg://u:p@localhost:5432/x -e REDIS_URL=redis://$RD:6379/15 \
  -e JWT_ACCESS_SECRET=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa -e JWT_REFRESH_SECRET=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb \
  -e SMOKE_REDIS_URL=redis://$RD:6379/0 agnohire-lms-backend:latest python /smoke/lms_side.py 2>&1)
echo "$LMS" | grep -v SCRIPT_SHA
A=$(echo "$CON" | grep SCRIPT_SHA | awk '{print $2}'); B=$(echo "$LMS" | grep SCRIPT_SHA | awk '{print $2}')
if [ -n "$A" ] && [ "$A" = "$B" ]; then echo "PASS the console and the LMS run the identical limiter script"; else echo "FAIL limiter scripts differ ($A vs $B)"; exit 1; fi
