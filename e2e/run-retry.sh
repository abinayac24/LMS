#!/bin/bash
# Throwaway rig only: reset, put the native python-fundamentals dataset in the rig catalogue, seed ONE failed import
# for synthetic-uni, run the Retry browser spec. Needs SCRATCH (see rig/rig-env.sh).
set -u
export MSYS_NO_PATHCONV=1 MOODLE_UPLOAD_MODE=${MOODLE_UPLOAD_MODE:-disabled}
cd "$(dirname "$0")" || exit 1
bash reset-moodle-rig.sh 2>&1 | tail -1
. rig/rig-env.sh
cp -r ../datasets/python-fundamentals "$SP/browser-datasets/"
docker run --rm "${RIG[@]}" -w /srv -e PYTHONPATH=/srv agnohire-lms-backend python /srv/rig/seed_failed_item.py 2>&1 | tail -2
SPEC=dataset-retry bash run-moodle.sh "$@" 2>&1 | cut -c1-300 | tail -60
