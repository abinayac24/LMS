<?php
declare(strict_types=1);

function status_for(string $method, bool $authenticated, bool $allowed, bool $exists, bool $validJson, bool $valid, bool $conflict): int
{
    if (!$authenticated) { return 401; }
    if (!$allowed) { return 403; }
    if (!$exists && $method !== 'POST') { return 404; }
    if (in_array($method, ['POST', 'PUT', 'PATCH'], true)) {
        if (!$validJson) { return 400; }
        if (!$valid) { return 422; }
        if ($conflict) { return 409; }
    }
    return match ($method) {
        'POST' => 201,
        'DELETE' => 204,
        default => 200,
    };
}

$cases = [
    ['GET', true, true, true, true, true, false],
    ['GET', false, true, true, true, true, false],
    ['DELETE', true, false, true, true, true, false],
    ['GET', true, true, false, true, true, false],
    ['POST', true, true, false, false, true, false],
    ['POST', true, true, false, true, false, false],
    ['POST', true, true, false, true, true, true],
    ['POST', true, true, false, true, true, false],
    ['DELETE', true, true, true, true, true, false],
];
foreach ($cases as $c) {
    printf("%-6s auth=%d allowed=%d exists=%d json=%d valid=%d conflict=%d -> %d\n", $c[0], $c[1], $c[2], $c[3], $c[4], $c[5], $c[6], status_for(...$c));
}
