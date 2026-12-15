<?php
declare(strict_types=1);

final class RememberMeStore
{
    /** @var array<string, array{user_id: int, validator_hash: string}> */
    private array $rows = [];

    public function issue(int $userId): string
    {
        $selector = bin2hex(random_bytes(8));
        $validator = bin2hex(random_bytes(32));
        $this->rows[$selector] = [
            'user_id' => $userId,
            'validator_hash' => hash('sha256', $validator),
        ];
        return $selector . ':' . $validator;
    }

    public function consume(string $cookie): ?int
    {
        $parts = explode(':', $cookie, 2);
        if (count($parts) !== 2) {
            return null;
        }
        [$selector, $validator] = $parts;
        $row = $this->rows[$selector] ?? null;
        if ($row === null) {
            return null;
        }
        unset($this->rows[$selector]);
        if (!hash_equals($row['validator_hash'], hash('sha256', $validator))) {
            return null;
        }
        return $row['user_id'];
    }

    public function count(): int
    {
        return count($this->rows);
    }
}

$store = new RememberMeStore();
$cookie = $store->issue(42);
echo 'Cookie length: ' . strlen($cookie) . PHP_EOL;
echo 'Stored tokens: ' . $store->count() . PHP_EOL;

$userId = $store->consume($cookie);
echo 'Valid cookie -> user ' . var_export($userId, true) . PHP_EOL;
$cookie = $store->issue($userId);
echo 'Rotated, stored tokens: ' . $store->count() . PHP_EOL;

echo 'Old cookie replayed -> ' . var_export($store->consume('0000000000000000:abc'), true) . PHP_EOL;

[$selector] = explode(':', $cookie);
$forged = $selector . ':' . str_repeat('0', 64);
echo 'Forged validator -> ' . var_export($store->consume($forged), true) . PHP_EOL;
echo 'Stored tokens after forgery: ' . $store->count() . PHP_EOL;
echo 'Malformed cookie -> ' . var_export($store->consume('garbage'), true) . PHP_EOL;
