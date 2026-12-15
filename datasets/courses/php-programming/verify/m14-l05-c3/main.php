<?php
declare(strict_types=1);

final class LoginThrottle
{
    /** @var array<string, list<int>> */
    private array $failures = [];

    public function __construct(private int $maxFailures = 3, private int $windowSeconds = 300)
    {
    }

    private function recent(string $email, int $now): array
    {
        $key = strtolower($email);
        $this->failures[$key] = array_values(array_filter(
            $this->failures[$key] ?? [],
            fn (int $t): bool => $t > $now - $this->windowSeconds
        ));
        return $this->failures[$key];
    }

    public function isBlocked(string $email, int $now): bool
    {
        return count($this->recent($email, $now)) >= $this->maxFailures;
    }

    public function recordFailure(string $email, int $now): void
    {
        $this->recent($email, $now);
        $this->failures[strtolower($email)][] = $now;
    }

    public function reset(string $email): void
    {
        unset($this->failures[strtolower($email)]);
    }
}

$throttle = new LoginThrottle();
foreach ([0, 10, 20] as $t) {
    $throttle->recordFailure('asha@example.com', $t);
}
$checks = [25, 299, 310, 330];
foreach ($checks as $t) {
    echo "t=$t blocked: " . var_export($throttle->isBlocked('ASHA@example.com', $t), true) . PHP_EOL;
}
$throttle->recordFailure('ben@example.com', 400);
$throttle->reset('ben@example.com');
echo 'ben after reset blocked: ' . var_export($throttle->isBlocked('ben@example.com', 401), true) . PHP_EOL;
