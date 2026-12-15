<?php
declare(strict_types=1);

final class Auth
{
    private string $dummyHash;

    /** @param array<string, array{id:int, hash:string}> $users */
    public function __construct(private array $users)
    {
        $this->dummyHash = password_hash('dummy-password', PASSWORD_DEFAULT);
    }

    public static function register(string $password): string
    {
        if (strlen($password) < 10) {
            throw new InvalidArgumentException('Password must have at least 10 characters');
        }
        return password_hash($password, PASSWORD_DEFAULT);
    }

    public function login(string $email, string $password): ?int
    {
        $user = $this->users[strtolower($email)] ?? null;
        $hash = $user['hash'] ?? $this->dummyHash;       // always verify something
        $ok = password_verify($password, $hash);
        return $ok && $user !== null ? $user['id'] : null;
    }
}

$hash = Auth::register('correct horse battery');
echo 'hash looks like a bcrypt/argon hash: ', str_starts_with($hash, '$') ? 'yes' : 'no', "\n";
echo 'hash is salted (two hashes differ): ', $hash !== Auth::register('correct horse battery') ? 'yes' : 'no', "\n";

$auth = new Auth(['asha@school.test' => ['id' => 7, 'hash' => $hash]]);
var_dump($auth->login('ASHA@school.test', 'correct horse battery'));
var_dump($auth->login('asha@school.test', 'wrong password'));
var_dump($auth->login('nobody@school.test', 'whatever'));
try {
    Auth::register('short');
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
echo 'needs rehash: ', password_needs_rehash($hash, PASSWORD_DEFAULT) ? 'yes' : 'no', "\n";
