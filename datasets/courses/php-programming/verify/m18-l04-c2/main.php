<?php
declare(strict_types=1);

final class ResetTokens
{
    /** @var array<string, array{user:int, expires:int, used:bool}> hash => record */
    private array $store = [];

    public function issue(int $userId, int $now, int $ttl = 3600): string
    {
        $token = bin2hex(random_bytes(32));
        $this->store[hash('sha256', $token)] = ['user' => $userId, 'expires' => $now + $ttl, 'used' => false];
        return $token;
    }

    public function consume(string $token, int $now): ?int
    {
        $key = hash('sha256', $token);
        $rec = $this->store[$key] ?? null;
        if ($rec === null || $rec['used'] || $rec['expires'] < $now) {
            return null;
        }
        $this->store[$key]['used'] = true;
        return $rec['user'];
    }
}

$tokens = new ResetTokens();
$t = $tokens->issue(42, 1000);
echo 'token length: ', strlen($t), "\n";
var_dump($tokens->consume($t, 1500));
var_dump($tokens->consume($t, 1501));
$t2 = $tokens->issue(42, 2000);
var_dump($tokens->consume($t2, 2000 + 3601));
var_dump($tokens->consume(md5('42'), 2000));
