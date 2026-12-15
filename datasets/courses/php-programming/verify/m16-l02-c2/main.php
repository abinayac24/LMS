<?php
declare(strict_types=1);

function satisfies_caret(string $version, string $constraint): bool
{
    // ^X.Y.Z means >= X.Y.Z and < (X+1).0.0 (for X >= 1)
    $base = ltrim($constraint, '^');
    [$major] = explode('.', $base);
    return version_compare($version, $base, '>=') && version_compare($version, ($major + 1) . '.0.0', '<');
}

foreach (['3.5.0', '3.9.1', '4.0.0', '3.4.9', '2.0.0'] as $v) {
    printf("%-6s satisfies ^3.5: %s\n", $v, satisfies_caret($v, '^3.5') ? 'yes' : 'no');
}
echo version_compare(PHP_VERSION, '8.3.0', '>=') ? "PHP 8.3 or newer\n" : "older PHP\n";
