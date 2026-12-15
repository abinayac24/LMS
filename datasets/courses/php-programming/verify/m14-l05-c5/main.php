<?php
declare(strict_types=1);

final class PasswordResets
{
    private const LIFETIME = 1800;

    /** @var array<string, array{user_id: int, expires: int}> keyed by sha256(token) */
    private array $rows = [];

    public function create(int $userId, int $now): string
    {
        $token = bin2hex(random_bytes(32));
        $this->rows[hash('sha256', $token)] = ['user_id' => $userId, 'expires' => $now + self::LIFETIME];
        return $token;
    }

    public function redeem(string $token, int $now): ?int
    {
        $key = hash('sha256', $token);
        $row = $this->rows[$key] ?? null;
        if ($row === null) {
            return null;
        }
        unset($this->rows[$key]);
        return $now <= $row['expires'] ? $row['user_id'] : null;
    }
}

$resets = new PasswordResets();
$token = $resets->create(7, 1000);
echo 'Token length: ' . strlen($token) . PHP_EOL;
echo 'Redeem at t=1500: ' . var_export($resets->redeem($token, 1500), true) . PHP_EOL;
echo 'Redeem again: ' . var_export($resets->redeem($token, 1501), true) . PHP_EOL;

$late = $resets->create(8, 1000);
echo 'Redeem after expiry: ' . var_export($resets->redeem($late, 2801), true) . PHP_EOL;
echo 'Unknown token: ' . var_export($resets->redeem(str_repeat('f', 64), 1000), true) . PHP_EOL;
