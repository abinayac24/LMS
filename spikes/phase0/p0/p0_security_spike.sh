#!/bin/sh
# P0 security / feasibility spike. Separate from (and does NOT touch) scripts/exercism_runner_spike.sh
# or work/exercism. Needs: Docker, Node (built-ins only, nothing is installed).
#
# Usage (from anywhere):  sh spikes/phase0/p0/p0_security_spike.sh [section ...]
# Sections: baseline limits integrity split exercises measure orphan scan validate   (default: all)
#
# Builds image lms-p0-harness (FROM the unmodified runner image) and runs short-lived, resource-limited
# containers named p0-* with label lms.p0=1. Evidence goes to spikes/phase0/p0/results/.
set -e
cd "$(dirname "$0")"
exec node run_p0.js "$@"
