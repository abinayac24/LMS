## Learning objectives

By the end of this lesson you will be able to:

- configure PHP safely for production (error display, logging, session settings),
- send security headers and explain what each one does,
- keep secrets out of source code using environment variables,
- design logging that helps investigations without leaking personal data,
- prepare a deployment checklist including dependency audits.

## Configuration

Many security problems come from configuration, not code. For a production server set `display_errors = Off` and `log_errors = On` so errors go to a log file and not to the browser, `expose_php = Off` to avoid advertising the PHP version, and `session.use_strict_mode = 1`, `session.cookie_httponly = 1`, `session.cookie_secure = 1` and `session.cookie_samesite = Lax`. Keep `allow_url_include` disabled (it is by default), and use `open_basedir` where practical. Use the production `php.ini` template that ships with PHP as a starting point and keep it in version control. Development and production must have different settings: verbose errors are useful on your laptop and dangerous on a public server.

## Document root and files

Only the `public` directory is reachable from the web. Configuration files, `.env`, source code, `vendor/`, database files and logs live outside it. Block access to hidden files (`.git`, `.env`) in the web server configuration. Uploaded files go to a directory where PHP is not executed, or outside the web root and are served through a script that checks permissions.

## Secrets

Database passwords, API keys and signing keys do not belong in source code or in version control. Provide them through **environment variables** or a secrets manager, read them once at start-up and fail fast with a clear message if one is missing. Rotate a secret immediately if it was ever committed, because removing it from the latest commit does not remove it from history.

## Security headers

| Header | Purpose |
|---|---|
| `Content-Security-Policy` | limits where scripts, styles and frames may load from; a strong defence against XSS |
| `X-Content-Type-Options: nosniff` | stops browsers guessing a different content type |
| `X-Frame-Options: DENY` or CSP `frame-ancestors` | prevents clickjacking |
| `Referrer-Policy: strict-origin-when-cross-origin` | limits information sent in the `Referer` header |
| `Strict-Transport-Security` | tells browsers to use HTTPS only (send over HTTPS) |
| `Permissions-Policy` | disables browser features you do not use |

## HTTPS

Every login page, API and session cookie must be served over HTTPS. Redirect HTTP to HTTPS and use the `Secure` cookie flag.

## Logging and monitoring

Log security-relevant events: failed and successful logins, permission denials, password changes, validation failures at boundaries and unexpected exceptions, each with a timestamp, a request id and the user id. Never log passwords, tokens, full card numbers or session ids, and be careful with personal data. Control characters in logged values must be removed or escaped so an attacker cannot forge log lines. Logs are only useful if someone reads alerts: set up monitoring for sudden spikes in failures.

## Dependencies and updates

Run `composer audit` regularly, update packages and PHP itself to supported versions, and remove packages you do not use. Pin versions with `composer.lock` and review changes when you update.

## Deployment checklist

Production `php.ini` applied; errors off in the browser and on in the log; HTTPS enforced; only `public/` exposed; secrets from the environment; database user with least privilege; backups tested; `composer install --no-dev --optimize-autoloader`; migrations run; headers set; log rotation configured.

#### Example: Security headers and an environment-based config

```php
<?php
declare(strict_types=1);

function security_headers(bool $https): array
{
    $h = [
        'Content-Security-Policy' => "default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'",
        'X-Content-Type-Options' => 'nosniff',
        'Referrer-Policy' => 'strict-origin-when-cross-origin',
        'Permissions-Policy' => 'camera=(), microphone=(), geolocation=()',
    ];
    if ($https) {
        $h['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains';
    }
    return $h;
}

final class Config
{
    public function __construct(private array $env) {}

    public function required(string $key): string
    {
        $value = $this->env[$key] ?? '';
        if ($value === '') {
            throw new RuntimeException("Missing required setting $key");
        }
        return $value;
    }

    public function get(string $key, string $default): string
    {
        return ($this->env[$key] ?? '') !== '' ? $this->env[$key] : $default;
    }
}

foreach (security_headers(true) as $name => $value) {
    echo "$name: $value\n";
}
echo count(security_headers(false)), " headers without HTTPS\n";

$config = new Config(['DB_DSN' => 'sqlite:/var/app/app.db', 'APP_ENV' => 'production']);
echo $config->required('DB_DSN'), ' ', $config->get('LOG_LEVEL', 'warning'), "\n";
try {
    $config->required('JWT_SECRET');
} catch (RuntimeException $e) {
    echo $e->getMessage(), "\n";
}
```

Expected output:

```text
Content-Security-Policy: default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
Strict-Transport-Security: max-age=31536000; includeSubDomains
4 headers without HTTPS
sqlite:/var/app/app.db warning
Missing required setting JWT_SECRET
```

Required secrets are read from the environment and the application stops with a clear message when one is missing, instead of running with an insecure default. HSTS is only added when the request is served over HTTPS.

#### Example: Safe logging: redaction and log-forging protection

```php
<?php
declare(strict_types=1);

final class SecurityLog
{
    private const SENSITIVE = ['password', 'token', 'authorization', 'session_id', 'card'];

    /** @var list<string> */
    public array $lines = [];

    public function event(string $event, array $context = []): void
    {
        foreach ($context as $k => $v) {
            $context[$k] = in_array(strtolower((string) $k), self::SENSITIVE, true) ? '[redacted]' : $this->clean((string) $v);
        }
        ksort($context);
        $pairs = array_map(fn ($k, $v) => "$k=\"$v\"", array_keys($context), $context);
        $this->lines[] = "event=$event " . implode(' ', $pairs);
    }

    private function clean(string $value): string
    {
        return mb_substr(preg_replace('/[\x00-\x1F\x7F]+/u', ' ', $value) ?? '', 0, 100);   // no line breaks, bounded length
    }
}

$log = new SecurityLog();
$log->event('login_failed', ['email' => "asha@school.test\nevent=login_ok user=admin", 'password' => 'hunter2', 'ip' => '203.0.113.9']);
$log->event('login_ok', ['user' => '7', 'token' => 'abc123']);
$log->event('note', ['text' => str_repeat('x', 300)]);
foreach ($log->lines as $line) {
    echo strlen($line) > 120 ? substr($line, 0, 117) . '...' : $line, "\n";
}
echo count($log->lines), " log lines (one per event)\n";
```

Expected output:

```text
event=login_failed email="asha@school.test event=login_ok user=admin" ip="203.0.113.9" password="[redacted]"
event=login_ok token="[redacted]" user="7"
event=note text="xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
3 log lines (one per event)
```

The forged line break in the email is replaced by a space, so the attacker cannot fake an `event=login_ok` entry. Secrets are redacted by key name and long values are cut.

## Common mistakes

- Leaving `display_errors` on in production.
- Committing `.env` files or API keys.
- Setting a CSP that allows `unsafe-inline` for scripts and then relying on it.
- Logging passwords or session tokens, or logging nothing at all.
- Running the database as an all-powerful user.
- Never updating PHP or dependencies.
