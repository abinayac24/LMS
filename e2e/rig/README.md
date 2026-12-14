# Throwaway browser-acceptance rig (synthetic data only)

Used by `e2e/tests/moodle-import.spec.ts` and `e2e/tests/moodle-uat.spec.ts`. **Never point these scripts at a real or shared database.**

* Database: a separate `lms_browser` created in the existing dev Postgres container (never `lms`). `seed_browser.py`, `seed_students.py` and `decide_browser.py` refuse to run against any other database name.
* Redis: database 14 of the dev Redis. Backend and worker: separate containers `lmsbr-backend` and `lmsbr-worker`.
* Content: converter test fixtures only (two approved packages, one unapproved copy), an INVENTED reviewer and rights holder. Nothing here is a real rights clearance.
* One-time: create the database (`CREATE DATABASE lms_browser OWNER lms_owner`, grants as in `infra/postgres/init/01-roles.sql`), start three Vite dev servers (staff 5180, student 5181 with `VITE_PORTAL=student`, second institution 5182) with `VITE_DEV_PROXY_TARGET=http://127.0.0.1:8100`, `VITE_API_URL=/api/v1` and `VITE_DEV_TENANT_SLUG` = `synthetic-uni` / `synthetic-uni` / `other-uni` (set `MSYS_NO_PATHCONV=1` in Git Bash).
* Reset and seed: `SCRATCH=<writable folder> bash e2e/reset-moodle-rig.sh`. Run: `bash e2e/run-moodle.sh` (both specs) or `SPEC=moodle-uat bash e2e/run-moodle.sh`.
* Remove afterwards: `docker rm -f lmsbr-backend lmsbr-worker`, stop the Vite servers; the database may be dropped.
