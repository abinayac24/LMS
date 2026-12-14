#!/usr/bin/env bash
# Release-candidate manifest (read-only): what exactly is being released.
#   bash infra/ops/release-manifest.sh > manifest.txt ; the last line is a SHA-256 over everything above the
#   "volatile" marker, so two runs on an unchanged tree produce the same digest (scanner/definition lines are volatile).
# Reads Git, the working tree, the running DEV stack (registrations, scanner) and the compose files. Writes nothing.
set -euo pipefail
cd "$(dirname "$0")/../.."
export MSYS_NO_PATHCONV=1
body() {
  echo "== git"; echo "branch: $(git rev-parse --abbrev-ref HEAD)"; echo "head:   $(git rev-parse HEAD)"
  echo "== changed and untracked files (status, sha256 of working copy)"
  git status --porcelain --untracked-files=all | sort -k2 | while IFS= read -r line; do
    f="${line:3}"; f="${f#\"}"; f="${f%\"}"
    if [ -f "$f" ]; then echo "${line:0:2} $(sha256sum "$f" | cut -c1-64) $f"; else echo "${line:0:2} - $f"; fi
  done
  echo "== source tree digests (tracked+untracked, excluding node_modules, caches)"
  for d in backend/app backend/alembic frontend/src datasets infra docker-compose.yml docker-compose.prod.yml .env.production.example; do
    printf '%s %s\n' "$(find "$d" -type f -not -path '*/node_modules/*' -not -name '*.pyc' -not -path '*/__pycache__/*' -print0 2>/dev/null | sort -z | xargs -0 sha256sum | sha256sum | cut -c1-64)" "$d"
  done
  echo "== migrations"; echo "head in repository: $(grep -h '^revision' backend/alembic/versions/*.py | sed 's/.*"\(.*\)".*/\1/' | sort | tail -1)"
  echo "== native packages (path-independent digest, as checked by the importer)"
  docker compose exec -T backend python -m app.scripts.register_native_datasets 2>&1 | grep -E "^(ok|would|MISMATCH|!!)" | sed 's/^\(ok *[^:]*\):.*\(sha256=.*\)/\1 \2/'
  echo "== registration identifiers (live DEV database, read-only)"
  docker compose exec -T postgres psql -U postgres -d lms -Atc "select id||' '||dataset_key||' '||classification||' '||package_sha256 from dataset_source_registrations order by dataset_key"
  echo "== required production variables (from docker-compose.prod.yml: required without a default)"
  grep -o '\${[A-Z_0-9]*:?' docker-compose.prod.yml | sed 's/\${//;s/:?//' | sort -u | tr '\n' ' '; echo
  echo "== optional production variables with defaults"
  grep -o '\${[A-Z_0-9]*:-' docker-compose.prod.yml | sed 's/\${//;s/:-//' | sort -u | tr '\n' ' '; echo
  echo "== worker"; grep -n "command: arq" docker-compose.prod.yml | sed 's/^[0-9]*: *//'
  echo "== image ids on this host (DEV build; production images must be recorded at build time)"
  docker image ls --no-trunc --format '{{.Repository}}:{{.Tag}} {{.ID}}' | grep -E "^agnohire-lms-(backend|frontend|student)" | sort
}
B="$(body)"; printf '%s\n' "$B"
echo "== volatile (excluded from the digest)"
echo "scanner: $(docker compose exec -T clamav clamdscan --version | tr -d '\r')"
echo "alembic live: $(docker compose exec -T postgres psql -U postgres -d lms -Atc 'select version_num from alembic_version')"
echo "generated: $(date -u +%FT%TZ)"
echo "MANIFEST-SHA256: $(printf '%s\n' "$B" | sha256sum | cut -c1-64)"
