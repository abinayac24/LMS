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
