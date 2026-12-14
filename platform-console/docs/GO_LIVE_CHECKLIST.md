# Online payments: go-live checklist

Tick every box, in order. Test mode first; live keys only at the end, entered by you in 5172, never in chat or files.
Related: `PAYMENTS_GO_LIVE.md` (CSP and webhook setup), `BACKUP_RECOVERY.md`.

## A. Before anything (test mode)
- [ ] `bash platform-console/scripts/online_payments_smoke/run.sh` prints ALL PASSED
- [ ] `bash platform-console/scripts/rate_limit_smoke/run.sh` prints two ALL PASSED lines and the limiter-script identity check
- [ ] Console and LMS lint, format, mypy and tests are clean; 5172 and 5173 tsc and eslint are clean
- [ ] Everything is still OFF by default: gateway disabled, every plan on "Request and approval"

## B. Infrastructure
- [ ] Production CSP deployed (`infra/caddy/Caddyfile.prod`); payment window opens with no "Refused to..." in the browser console
- [ ] Console API reachable over HTTPS with a valid certificate; `/api/v1/webhooks/razorpay` public, the rest restricted as intended
- [ ] Redis is running for the console and the LMS (rate limits and the payment pause need it)
- [ ] Console worker is running (reminders, stale-order expiry, overdue notices); exactly one instance
- [ ] SMTP configured in both apps; a real receipt email reaches an inbox

## C. Data safety (needs your explicit go-ahead; touches `LMS_v2`)
- [ ] A full backup of `LMS_v2` exists (needs a superuser), restored once on a scratch server and checked
- [ ] Kill-the-server drill passed: stop the API mid-payment, restart, the payment settles once (webhook or retry)

## D. Razorpay test-mode pilot (Horizon)
- [ ] Keys and webhook secret entered in 5172 Billing settings; Test connection is green
- [ ] Way 1: hold-until-paid request paid by card, then by UPI; plan activates, invoice paid, receipt emailed
- [ ] Way 2: Buy now on a self-serve plan; invoice issued, plan applied, Super Admin notified
- [ ] Failed payment and cancelled window leave nothing invoiced or changed
- [ ] Tab closed right after paying: the webhook still activates the plan
- [ ] Replayed webhook changes nothing
- [ ] Refresh mid-"Preparing", then Buy now again: the SAME order resumes (no 409); Cancel on the banner frees it
- [ ] Start plan A, close, choose plan B: the old order is retired, B proceeds
- [ ] Pay, close the tab at once, reopen after 1-2 minutes: plan active, "Payment received" note, receipt email
- [ ] Two tabs: the second shows "a payment is in progress in another window"
- [ ] Stop the console for a minute during "Preparing": a clear message and Try again, no endless spinner
- [ ] 5172 Reconciliation: webhook status is ok (not never/missing); Check now and Cancel work on an unfinished order
- [ ] Refund in the Razorpay dashboard: payment reversed, invoice unpaid, alert shown, plan NOT removed
- [ ] 5172 Reconciliation shows no mismatches; the paused-institutions card lifts a hold
- [ ] Repeated bad payments pause that institution's starts; already-made payments still settle
- [ ] Over-limit downgrade is refused with exact numbers; approval-only plan shows no Buy now
- [ ] Students see no plan, billing, invoices or payment screens anywhere (5174)
- [ ] Audit log shows every step; no card data, secret or password appears in any log

## E. Go live (last)
- [ ] Razorpay account is activated for live payments; currencies you charge are enabled
- [ ] Live webhook created with its OWN secret and the same event list
- [ ] You enter the live key id, key secret and webhook secret in 5172 and switch mode to live
- [ ] One small real payment succeeds end to end, then is refunded and reconciled
- [ ] Switch plans to self-serve one at a time, starting with one pilot plan

## F. After launch
- [ ] Check Reconciliation daily for the first week, then weekly
- [ ] Watch the payment-failure alerts and the paused list
- [ ] Rotate the Razorpay keys and webhook secret on a schedule; update 5172 each time

## Rollback
Switch the gateway off in 5172 Billing settings (existing plans and invoices are unaffected; manual payments still work), or set a plan back to "Request and approval". Nothing needs a deploy.

Sign-off: ____________  Date: ____________
