#!/bin/bash
# Runs the Moodle browser acceptance against the throwaway rig (docs/MOODLE_INTEGRATION_READINESS.md section 28).
# Points NODE_PATH at the pnpm store because the local link layout is broken; normal use is `pnpm test`.
cd "$(dirname "$0")" || exit 1
export MSYS_NO_PATHCONV=1
P="$(pwd -W)/node_modules/.pnpm"
export NODE_PATH="$P/@playwright+test@1.49.1/node_modules;$P/playwright@1.49.1/node_modules;$P/playwright-core@1.49.1/node_modules"
E2E_MOODLE=1 exec node "$P/playwright@1.49.1/node_modules/playwright/cli.js" test ${SPEC:-moodle-} --reporter=list "$@"
