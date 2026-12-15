<?php
declare(strict_types=1);

final class TokenAuth
{
    /** @var array<string, array{user:string, scopes:list<string>, expires:int}> hash => record */
    private array $tokens = [];

    public function issue(string $user, array $scopes, int $expires): string
    {
        $token = bin2hex(random_bytes(24));
        $this->tokens[hash('sha256', $token)] = ['user' => $user, 'scopes' => $scopes, 'expires' => $expires];
        return $token;
    }

    /** @return array{int, string} status and message */
    public function check(?string $header, string $scope, int $now): array
    {
        if ($header === null || !str_starts_with($header, 'Bearer ')) {
            return [401, 'Missing bearer token'];
        }
        $hash = hash('sha256', substr($header, 7));
        foreach ($this->tokens as $stored => $record) {
            if (hash_equals($stored, $hash)) {
                if ($record['expires'] < $now) { return [401, 'Token expired']; }
                return in_array($scope, $record['scopes'], true) ? [200, "OK for {$record['user']}"] : [403, 'Missing scope ' . $scope];
            }
        }
        return [401, 'Invalid token'];
    }
}

$auth = new TokenAuth();
$token = $auth->issue('asha', ['books:read'], 2000);
foreach ([
    [null, 'books:read', 1000],
    ['Bearer ' . $token, 'books:read', 1000],
    ['Bearer ' . $token, 'books:write', 1000],
    ['Bearer ' . $token, 'books:read', 3000],
    ['Bearer wrong-token', 'books:read', 1000],
] as [$header, $scope, $now]) {
    [$status, $message] = $auth->check($header, $scope, $now);
    echo "$status $message\n";
}
