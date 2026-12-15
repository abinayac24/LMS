## Learning objectives

By the end of this practice lesson you will be able to:

- write standalone CLI PHP scripts producing aligned multi-line output cleanly,
- spot and fix classic PHP starter syntax errors (missing `$`, missing `;`, mismatched quotes, misplaced closing `?>`),
- verify calculations and text formatting deterministically using `printf` and `number_format`.

## Exercise 1 (beginner): Personal welcome card

Print a clean boxed banner showing a developer name, language version (`PHP 8`), target hours, and daily pace using `str_repeat` and `printf`.

## Exercise 2 (intermediate): Quick invoice receipt

Given item unit price `$price = 29.50`, quantity `$qty = 3`, and 8% tax rate, compute subtotal, tax, and formatted grand total with two decimals (`number_format(..., 2)`).

## Exercise 3 (debugging): Four classic starter mistakes

Spot why the broken snippet below fails in PHP 8:
```php
<?php
name = "Asha"           // BUG 1: missing $ before variable name AND missing ;
echo 'Hello $name\n';   // BUG 2: single quotes do not expand $name or \n
```
Always start variable names with `$`, terminate every statement with `;`, and use double quotes `"..."` whenever you want variable interpolation or `\n` newlines!

## Exercise 4 (advanced): Real-world system diagnostics summary

Format a concise environment diagnostic report showing strict types check (`get_debug_type`), memory usage formatted cleanly, and server vs CLI mode check without leaking environment secrets.

## Walkthrough and checks

Before running the solutions below, notice how `str_repeat('-', 38)` builds clean divider rules, `number_format($val, 2)` pads trailing decimal zeroes consistently, and keeping all pure PHP files free of trailing `?>` ensures zero accidental header corruption when you scale up to web endpoints in Module 7.

#### Example: Solutions 1, 2 & 4: welcome banner, receipt math and safe diagnostics

```php
<?php
declare(strict_types=1);

// Ex 1: Welcome card
$divider = str_repeat('-', 34);
echo $divider . "\n";
printf("| %-30s |\n", "Learner: Bilal Khan");
printf("| %-30s |\n", "Track  : PHP 8 Backend");
echo $divider . "\n";

// Ex 2: Receipt calculation
$unitPrice = 29.50;
$qty = 3;
$subtotal = $unitPrice * $qty;
$tax = $subtotal * 0.08;
$total = $subtotal + $tax;
echo "Subtotal: $" . number_format($subtotal, 2) . "\n";
echo "Tax (8%): $" . number_format($tax, 2) . "\n";
echo "Total   : $" . number_format($total, 2) . "\n";

// Ex 4: Safe diagnostics
$mode = PHP_SAPI;
echo "Mode: $mode | Type check: " . get_debug_type($total) . "\n";
```

Expected output:

```text
----------------------------------
| Learner: Bilal Khan            |
| Track  : PHP 8 Backend         |
----------------------------------
Subtotal: $88.50
Tax (8%): $7.08
Total   : $95.58
Mode: cli | Type check: float
```

- `number_format($val, 2)` formats floats cleanly to two fixed decimal places (`88.50`).
- `get_debug_type($total)` returns `'float'` cleanly in PHP 8.

## How to work through these exercises

Attempt each exercise on your own before reading the walkthrough. Write the smallest script that produces the requested output, run it from the terminal, and only then improve it. When the output differs from what you expected, do not guess: print the intermediate values with `var_dump()` and compare them with your mental model, because finding where the two differ is the actual skill being practised. Keep your solutions; later modules reuse several of these small scripts, and comparing your first and second attempt after a week is a good measure of progress.
