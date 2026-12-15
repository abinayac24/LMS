<?php
declare(strict_types=1);

final class RateLimiter
{
    private array $counts = [];

    public function __construct(private int $limit, private int $window) {}

    /** @return array{int, array<string,string>} */
    public function hit(string $client, int $now): array
    {
        $bucket = intdiv($now, $this->window);
        $key = "$client:$bucket";
        $this->counts[$key] = ($this->counts[$key] ?? 0) + 1;
        $remaining = max(0, $this->limit - $this->counts[$key]);
        $headers = ['X-RateLimit-Limit' => (string) $this->limit, 'X-RateLimit-Remaining' => (string) $remaining];
        if ($this->counts[$key] > $this->limit) {
            $headers['Retry-After'] = (string) ((($bucket + 1) * $this->window) - $now);
            return [429, $headers];
        }
        return [200, $headers];
    }
}

function cors_headers(string $origin, array $allowed): array
{
    if (!in_array($origin, $allowed, true)) { return []; }
    return [
        'Access-Control-Allow-Origin' => $origin,
        'Access-Control-Allow-Methods' => 'GET, POST, PUT, DELETE',
        'Access-Control-Allow-Headers' => 'Authorization, Content-Type',
        'Vary' => 'Origin',
    ];
}

$limiter = new RateLimiter(3, 60);
foreach ([0, 5, 10, 15, 59, 60] as $t) {
    [$status, $h] = $limiter->hit('client-1', $t);
    echo "t=$t $status remaining={$h['X-RateLimit-Remaining']}", isset($h['Retry-After']) ? " retry-after={$h['Retry-After']}" : '', "\n";
}
echo json_encode(cors_headers('https://app.example', ['https://app.example'])), "\n";
echo json_encode(cors_headers('https://evil.example', ['https://app.example'])), "\n";
