#!/bin/sh
# Spike: run an Exercism practice exercise through the real Exercism python test-runner image.
# Usage (from spikes/phase0): sh scripts/exercism_runner_spike.sh
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
EX="$ROOT/src/exercism-python/exercises/practice/hello-world"
WORK="$ROOT/work/exercism"
rm -rf "$WORK"; mkdir -p "$WORK/pass" "$WORK/fail" "$WORK/out-pass" "$WORK/out-fail"

docker build -q -t phase0-python-test-runner "$ROOT/src/python-test-runner" >/dev/null

# PASS case: official example solution
cp "$EX"/hello_world_test.py "$WORK/pass/"
cp "$EX"/.meta/example.py "$WORK/pass/hello_world.py"
# FAIL case: wrong solution
cp "$EX"/hello_world_test.py "$WORK/fail/"
printf 'def hello():\n    return "Wrong"\n' > "$WORK/fail/hello_world.py"

for c in pass fail; do
  MSYS_NO_PATHCONV=1 docker run --rm --network none \
    -v "$WORK/$c:/solution" -v "$WORK/out-$c:/output" \
    phase0-python-test-runner hello-world /solution /output
  echo "=== $c: results.json ==="
  cat "$WORK/out-$c/results.json"; echo
done
