## Learning objectives

By the end of this lesson you will be able to:

- declare reusable functions with scalar/object parameter types, return types (`int`, `string`, `void`), nullable types (`?string`), and union types (`int|float`),
- understand how `declare(strict_types=1);` prevents silent string-to-int coercion bugs at call sites,
- use default parameter values and PHP 8 **named arguments** cleanly (`formatPrice(amount: 42.5, currency: 'EUR')`).

## Modern typed PHP functions

In old PHP, passing `"15"` to a function expecting `int` silently coerced `"15"` (or worse, `"15abc"` in PHP 7!) into `15`. Modern PHP solves this cleanly:
1. Add parameter and return types: `function applyDiscount(float $price, int $percent): float`.
2. Add **`declare(strict_types=1);`** as the **first statement** in every `.php` file. Now passing `"15"` where `int` is expected throws a `TypeError` immediately instead of hiding data bugs! Note one nuance: `int` is still safely accepted where `float` is expected (`5` -> `5.0`), whereas `string` is strictly rejected.
3. Use nullable (`?string`) when `null` is valid, or union types (`int|float`) when either numeric type fits.

## Default values and named arguments

Parameters with default values (`string $currency = 'USD'`) must come after required parameters. Since PHP 8.0, callers can pass arguments by parameter name in any order and skip optional defaults cleanly: `createUser(name: 'Asha', active: false)`.

## Real-world application and common mistakes

Typed domain helpers, API validators, and service classes catch type mismatches instantly during unit testing instead of subtly storing corrupted strings into databases.

Common mistakes:
- Writing `declare(strict_types=1);` after other statements or inside a function (it MUST be the very first statement after `<?php`, and it applies per-file to calls made *from* that file!).
- Ignoring `void` vs `?string` return types — forgetting to `return` a value on one branch throws a `TypeError` at runtime.

#### Example: Typed functions, strict_types, union types and named arguments

```php
<?php
declare(strict_types=1);

function formatMoney(int|float $amount, string $currency = 'USD', int $decimals = 2): string
{
    return $currency . ' ' . number_format((float) $amount, $decimals);
}

function findCode(?string $raw): ?string
{
    if ($raw === null) {
        return null;
    }
    $clean = strtoupper(trim($raw));
    return $clean === '' ? null : $clean;
}

echo formatMoney(49.5) . "\n";
echo formatMoney(decimals: 0, amount: 1500, currency: 'JPY') . "\n";
echo "Null test: " . (findCode(null) ?? 'none') . "\n";
echo "Code test: " . (findCode('  php-8 ') ?? 'none') . "\n";

try {
    // strict_types=1 rejects string '10' for int $decimals
    echo formatMoney(10, decimals: '2');
} catch (TypeError $e) {
    echo "Caught TypeError: strict types rejected string!\n";
}
```

Expected output:

```text
USD 49.50
JPY 1,500
Null test: none
Code test: PHP-8
Caught TypeError: strict types rejected string!
```

- Named arguments (`decimals: 0, amount: 1500, currency: 'JPY'`) skip middle defaults and self-document call sites.
- Because `declare(strict_types=1);` is enabled, passing `'2'` for `int $decimals` throws a `TypeError` immediately instead of coercing silently.
