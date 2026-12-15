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
