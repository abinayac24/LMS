# Backup and recovery (plans, subscriptions, billing)

Scope: the Super Admin console's data (Postgres schema `platform`, database `LMS_v2`) and what to do
when a part of the billing flow fails. Never put a database password in a file, ticket or chat; pass
it through the environment (`PGPASSWORD`) for the one command.

## What holds money-relevant data
| Data | Where | Notes |
|---|---|---|
| Plans, limits, subscriptions, requests | schema `platform` | plan, limit, subscription and plan-request tables (see the `platform` Alembic chain `p0001` onward) |
| Invoices, lines, taxes, payments | schema `platform` | never deleted, only voided or reversed |
| Billing settings, invoice numbers | schema `platform` | company and bank lines, taxes, the yearly number counter |
| Audit trail | `audit_events` | append-only; keep it with every backup |
| Reminders sent | `plan_reminders` | prevents duplicate reminders after a restore |
| Institution snapshot (what the LMS enforces) | LMS Redis + LMS tables | rebuilt from the console by re-saving the subscription (see below) |

## Backup
- Take a logical backup of the whole database before every release that has a migration, and on a
  schedule (at least daily). Use the owner account, not the app roles:
  `pg_dump --format=custom --file=lms_v2_<date>.dump <connection of the migrator>`
  Dump the whole database so the LMS and the console stay consistent with each other.
- Keep at least 14 daily copies and 6 monthly copies, on a different machine from the database.
- Test a restore on a scratch database at least once a quarter: restore, run the console, open an
  invoice and the audit trail.

## Restore
1. Stop `platform-api`, `platform-worker`, `backend` and the LMS workers so nothing writes.
2. Restore into the database (`pg_restore --clean --if-exists --dbname <db> <dump>`), or into a
   scratch database first.
3. Start the console and the LMS. Check Plans and Billing, one invoice, and the audit trail.
4. Reminders and notices are recorded in the database, so none is sent twice after a restore.
5. If the restore is older than recent payments, re-enter those payments from the paper trail
   (Invoices, Record payment). Never edit a payment row; reverse and re-record.

## Failure recovery
| Symptom | Cause | What to do |
|---|---|---|
| Institution shows the old plan after approval | the LMS was down when the plan was applied | Open the institution in 5172 and re-save the plan or enforcement mode; the snapshot is pushed again. Check the LMS link (`PLATFORM_SERVICE_KEY` equals `AGNOHIRE_LMS_SERVICE_KEY`) |
| Request stuck in "Awaiting payment" after the invoice was paid | applying the plan failed after the payment was saved | In Plan requests (5172) use "Apply plan again" on the row (shown for Awaiting payment requests). If it keeps failing, read the console log for the apply error; the fallback is to reverse the payment and record it again |
| Plan applied but no invoice | invoice creation failed after the plan was applied | Raise the invoice by hand (Invoices, New invoice) for that institution |
| Institution wants to withdraw an approved request | invoice unpaid | The institution uses "Withdraw request" in 5173 (voids the unpaid invoice). If a payment exists, reverse the payment first in 5172, then void the invoice |
| Email not delivered (invoice, reminder) | SMTP settings wrong or mail server down | Fix Notification Management (5172) and use its test-send. The approval and invoice screens say when an e-mail could not be sent; the invoice itself is still saved |
| Wrong enforcement on an institution | enforce switched on by mistake | Set the institution back to `report_only` in 5172; the LMS applies it on the next request |
| Redis down | snapshot cannot be read | The LMS fails open (nothing is refused) and reads the database; restart Redis and nothing else is needed |

## Before real money moves online (Phase 8b)
- Verify a restore end to end once (above).
- Keep the gateway's own transaction list as the second record to reconcile against.
- Webhook events must be idempotent (a repeated event never records a second payment).

## Drill record (2026-12-07)
- Ran on a throwaway Postgres container only (never `LMS_v2`): console schema migrated, `pg_dump -Fc`,
  `pg_restore` into a second database, row counts of all 20 tables compared: no mismatches.
- Limit: that database had no data and no LMS tables, so the `platform` schema (plans, invoices,
  payments) was not part of it (its migrations need the LMS tables). A full drill needs a copy of the
  real database: restore a real dump into a scratch database and compare invoice and payment totals.
  Do this once before Phase 8b.
