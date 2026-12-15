## Learning objectives

- Apply variables, types and operators to small calculations.
- Read and fix type-related bugs.
- Format numeric results for people to read.

Work through the exercises in order. Write each program in its own file (for example `ex1.php`) and run it with
`php ex1.php`. Compare your output with the expected output, then read the solution.

## Exercise 1 (beginner): temperature converter

Store a temperature of 25 degrees Celsius in a variable. Compute Fahrenheit with `F = C * 9 / 5 + 32` and Kelvin
with `K = C + 273.15`, and print:

```text
25 C = 77 F
25 C = 298.15 K
```

## Exercise 2 (intermediate): type report

Create four variables: `$quantity = "12"` (a string from a form), `$unitPrice = 2.5`, `$inStock = "0"` and
`$discount = null`. Print the `get_debug_type` of each, convert `$quantity` to an int with a cast, compute the
total, decide whether the item is in stock using a boolean cast, and use `??` to apply a default discount of 0.

## Exercise 3 (advanced): time breakdown

Given `$seconds = 100000`, compute days, hours, minutes and remaining seconds using `intdiv` and `%`, and print
`100000 seconds = 1 day(s), 3 hour(s), 46 minute(s), 40 second(s)`.

## Exercise 4 (debugging): the broken total

This program should print `Three items` and `Total: 59.97`, but it has three problems. Find them before you look
at the solution.

```php
<?php
declare(strict_types=1);

$price = 19.99
$quantity = "3";
if ($quantity === 3) {
    echo "Three items";
}
$total = $price * $quantity;
echo "Total: $total";
```

Problems:

1. A missing semicolon after `19.99` causes a parse error (`syntax error, unexpected variable "$quantity"`).
2. `$quantity` is the string `"3"`, so `$quantity === 3` (string vs int) is always false. Convert the input once,
   with `(int)`, then compare with `===`.
3. No `\n` is printed, so both lines run together.

## Exercise 5 (real-world scenario): invoice line

A shop sells 3 chairs at 249.50 each. The customer gets a 10% discount and then 18% tax is added on the
discounted amount. Print a clear breakdown with two decimals, using constants for the rates and
`number_format($value, 2)` to display money.

#### Example: Solution 1: temperature converter

```php
<?php
declare(strict_types=1);

$celsius = 25;
$fahrenheit = $celsius * 9 / 5 + 32;
$kelvin = $celsius + 273.15;

echo "$celsius C = $fahrenheit F\n";
echo "$celsius C = $kelvin K\n";
```

Expected output:

```text
25 C = 77 F
25 C = 298.15 K
```

- `25 * 9` is 225, `225 / 5` is exactly 45 (an int), plus 32 gives 77.
- Adding the float 273.15 makes `$kelvin` a float, printed as 298.15.

#### Example: Solution 2: type report

```php
<?php
declare(strict_types=1);

$quantity = "12";
$unitPrice = 2.5;
$inStock = "0";
$discount = null;

echo get_debug_type($quantity), " ", get_debug_type($unitPrice), " ",
    get_debug_type($inStock), " ", get_debug_type($discount), "\n";

$qty = (int) $quantity;
$total = $qty * $unitPrice;
$available = (bool) $inStock;
$appliedDiscount = $discount ?? 0;

echo "Quantity as int: $qty\n";
echo "Total: $total\n";
echo "In stock: ", $available ? "yes" : "no", "\n";
echo "Discount: $appliedDiscount\n";
```

Expected output:

```text
string float string null
Quantity as int: 12
Total: 30
In stock: no
Discount: 0
```

- Form input always arrives as strings, which is why `$quantity` and `$inStock` are strings.
- `(int) "12"` gives 12; `12 * 2.5` is the float 30.0, which `echo` prints as `30`.
- `(bool) "0"` is `false`: `"0"` is one of the falsy strings.
- `$discount ?? 0` replaces the `null` with 0.

#### Example: Solution 3: time breakdown

```php
<?php
declare(strict_types=1);

$seconds = 100000;
$days = intdiv($seconds, 86400);
$rest = $seconds % 86400;
$hours = intdiv($rest, 3600);
$rest %= 3600;
$minutes = intdiv($rest, 60);
$secs = $rest % 60;

echo "$seconds seconds = $days day(s), $hours hour(s), $minutes minute(s), $secs second(s)\n";
```

Expected output:

```text
100000 seconds = 1 day(s), 3 hour(s), 46 minute(s), 40 second(s)
```

- A day has 86400 seconds: `intdiv` gives 1 whole day and `%` leaves 13600 seconds.
- 13600 contains 3 whole hours (10800), leaving 2800; `%=` updates `$rest` in place.
- 2800 seconds are 46 minutes (2760) and 40 seconds.

#### Example: Solution 4: the fixed total

```php
<?php
declare(strict_types=1);

$price = 19.99;
$quantity = (int) "3";
if ($quantity === 3) {
    echo "Three items\n";
}
$total = $price * $quantity;
echo "Total: $total\n";
```

Expected output:

```text
Three items
Total: 59.97
```

- The semicolon is restored after `19.99`.
- The input is converted once with `(int)`, so the strict comparison with the int 3 succeeds.
- `19.99 * 3` is printed as 59.97 (echo rounds the tiny float error for display).

#### Example: Solution 5: invoice line

```php
<?php
declare(strict_types=1);

const DISCOUNT_RATE = 0.10;
const TAX_RATE = 0.18;

$unitPrice = 249.50;
$quantity = 3;

$subtotal = $unitPrice * $quantity;
$discount = $subtotal * DISCOUNT_RATE;
$taxable = $subtotal - $discount;
$tax = $taxable * TAX_RATE;
$total = $taxable + $tax;

echo "Subtotal: ", number_format($subtotal, 2), "\n";
echo "Discount: -", number_format($discount, 2), "\n";
echo "Taxable:  ", number_format($taxable, 2), "\n";
echo "Tax 18%:  ", number_format($tax, 2), "\n";
echo "Total:    ", number_format($total, 2), "\n";
```

Expected output:

```text
Subtotal: 748.50
Discount: -74.85
Taxable:  673.65
Tax 18%:  121.26
Total:    794.91
```

- Constants hold the two rates so they are defined once and named clearly.
- The calculation keeps full precision; only the display is rounded with `number_format(..., 2)`, which also
  always shows two decimals (`748.50` instead of `748.5`).
- The tax is 121.257, displayed as 121.26; the total 794.907 is displayed as 794.91.

## Check yourself

- Could you explain, for each solution, which values are ints, which are floats and why?
- In Exercise 5, what changes if the store keeps prices in integer cents (24950)? Try rewriting it that way.
