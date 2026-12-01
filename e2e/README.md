# End-to-end tests (Playwright)

Isolated from the app: nothing in `frontend/` or `backend/` imports this folder.

Run against a running dev stack (`docker compose up -d backend` and `npx pnpm@9 dev` in `frontend/`):

```
cd e2e
npx --yes pnpm@9 install
E2E_PASSWORD=<seeded demo password> npx --yes pnpm@9 test
```

- The demo accounts and password come from `backend/app/scripts/seed_demo.py` (development only).
  The password is read from `E2E_PASSWORD`; without it the role tests are skipped.
- Tests use the installed Google Chrome (`channel: "chrome"`): no browser download.
- The tests are read-only: they sign in, look at screens and download one CSV; they create nothing.
- The login endpoint is rate limited per IP (10/min), so every test signs in once.
- `E2E_STAFF_ONLY_EVENT` (default `S3 Staff Meeting`) names a staff-only calendar event that, if it
  exists in the dev data, students must not see.
