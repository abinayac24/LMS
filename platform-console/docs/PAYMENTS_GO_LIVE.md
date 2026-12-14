# Online payments: production CSP and webhook URL

Placeholders in `<angle brackets>`: fill in once the real domains are known. Nothing here contains a secret.

## 1. Content-Security-Policy (institution app, 5173 in production)

Already applied in `infra/caddy/Caddyfile.prod` (site block of the SPA). Added to the strict policy:

| Directive | Added | Why |
|---|---|---|
| `script-src` | `https://checkout.razorpay.com` | Razorpay's checkout script |
| `frame-src` | `https://api.razorpay.com https://checkout.razorpay.com` | the payment window |
| `connect-src` | `https://api.razorpay.com https://lumberjack.razorpay.com https://checkout.razorpay.com` | its API and event calls |
| `img-src` | `https://*.razorpay.com` | bank/method logos |

Everything else stays `'self'`. After deploying, open the payment window once in a browser with DevTools
open: any "Refused to ..." console line names a missing origin. Add only that origin.

The student portal never loads Razorpay, so it needs no change.

## 2. Webhook URL (console API)

Razorpay calls the console, not the browser, so the console API's route must be reachable from the internet:

    https://<console-api-domain>/api/v1/webhooks/razorpay

Only that one path needs to be public. Keep the rest of the console API and the 5172 UI as restricted as you like.
Caddy example for the console host (adjust upstream name to your compose service):

    <console-api-domain> {
        encode zstd gzip
        handle /api/v1/webhooks/razorpay {
            request_body { max_size 1MB }
            reverse_proxy platform-api:8011
        }
        handle /api/* { reverse_proxy platform-api:8011 }   # or restrict by IP/VPN
    }

HTTPS with a valid certificate is required by Razorpay.

## 3. Razorpay dashboard setup (done by you, test mode first)

1. Settings > Webhooks > Add. URL as above.
2. Secret: invent a long random string. Paste the SAME string into 5172 > Billing settings > Payment gateway
   (webhook secret field). Never put it in chat or files.
3. Active events: `payment.captured`, `payment.failed`, `order.paid`, `refund.processed`, `refund.created`, `refund.failed`.
4. Save. Use "Send test webhook"; the console must answer 200.

## 4. Verify

- Make one test payment; close the browser tab right after paying. The plan must still activate and the receipt email must go
  (this proves the webhook path).
- In the Razorpay dashboard, open the webhook log: deliveries show 200. A 400 means the secret differs; a timeout means the URL is not public.
- Replay a delivery from the dashboard: nothing changes (idempotent).
- 5172 > Reconciliation shows no mismatches.

## 5. Go live (last, by you)

Switch Razorpay to live mode, create a live webhook with its own secret, enter the live key id, key secret and webhook secret in
5172, set mode to live. Test with a small real payment and refund it.
