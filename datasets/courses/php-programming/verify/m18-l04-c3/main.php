<?php
declare(strict_types=1);

final class LoginThrottle
{
    /** @var array<string, list<int>> */
    private array $failures = [];

    public function __construct(private int $max = 5, private int $window = 600, private int $lock = 900) {}

    public function isLocked(string $key, int $now): bool
    {
        $recent = array_filter($this->failures[$key] ?? [], fn (int $t) => $t > $now - $this->window);
        if (count($recent) < $this->max) {
            return false;
        }
        return max($recent) + $this->lock > $now;
    }

    public function fail(string $key, int $now): void
    {
        $this->failures[$key][] = $now;
    }
}

function attempt(LoginThrottle $t, string $email, string $password, int $now, array $users): string
{
    $key = strtolower($email);                              // tracked for unknown emails too
    if ($t->isLocked($key, $now)) {
        return 'Too many attempts, try again later';
    }
    $hash = $users[$key] ?? password_hash('dummy', PASSWORD_DEFAULT);
    if (password_verify($password, $hash) && isset($users[$key])) {
        return 'Welcome';
    }
    $t->fail($key, $now);
    return 'Invalid email or password';
}

$users = ['asha@school.test' => password_hash('correct-password', PASSWORD_DEFAULT)];
$t = new LoginThrottle();
foreach ([0, 10, 20, 30, 40] as $time) {
    echo attempt($t, 'asha@school.test', 'guess', $time, $users), "\n";
}
echo attempt($t, 'asha@school.test', 'correct-password', 50, $users), "\n";
echo attempt($t, 'asha@school.test', 'correct-password', 1000, $users), "\n";
echo attempt($t, 'ghost@school.test', 'x', 1001, $users), "\n";
