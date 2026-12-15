<?php
declare(strict_types=1);

function is_valid_username(string $name): bool
{
    return preg_match('/^[a-z][a-z0-9_]{2,19}$/D', $name) === 1;
}

/** @return list<array{string, bool}> */
function username_cases(): array
{
    return [
        ['asha', true],
        ['a1_', true],
        ['ab', false],
        ['1abc', false],
        ['Asha', false],
        [str_repeat('a', 20), true],
        [str_repeat('a', 21), false],
        ["asha\n", false],
        ['', false],
        ['rm -rf', false],
    ];
}

$failures = 0;
foreach (username_cases() as $i => [$input, $expected]) {
    $actual = is_valid_username($input);
    $ok = $actual === $expected;
    $failures += $ok ? 0 : 1;
    printf("%2d %-6s %s\n", $i + 1, $ok ? 'PASS' : 'FAIL', json_encode($input));
}
echo $failures === 0 ? "all cases passed\n" : "$failures failed\n";
