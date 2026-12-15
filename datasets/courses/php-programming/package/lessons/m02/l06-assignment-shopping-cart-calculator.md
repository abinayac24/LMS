## Learning objectives

- Combine variables, constants, operators and formatted output into a complete program.
- Apply defaults with `??` and decisions with the ternary operator.

Read the brief, write your own program, and only then compare it with the reference solution.

## Assignment: Shopping Cart Calculator

Write `cart.php`, which prints a receipt for a cart of three items. Store each item's name, unit price and
quantity in variables. Store the tax rate (8%), the free-shipping threshold (50.00) and the shipping fee (4.99)
in constants. The order may contain an optional coupon amount in an array `$order = ["coupon" => 5.0];` (the key
can be missing; your program must then use 0). Shipping is free when the subtotal (before the coupon) is at
least the threshold. Tax is charged on the subtotal minus the coupon and rounded to two decimals. Print every
line with two decimals and aligned columns using `printf`.

Expected output for the given data:

```text
Notebook     4 x    3.25 =    13.00
Pen         10 x    1.10 =    11.00
Backpack     1 x   24.90 =    24.90
Subtotal:                     48.90
Coupon:                       -5.00
Tax (8%):                      3.51
Shipping:                      4.99
Total:                        52.40
```

`printf("%-10s %3d x %7.2f = %8.2f\n", $name, $qty, $price, $lineTotal)` prints one line: `%-10s` is a string
left-aligned in 10 characters, `%3d` an integer right-aligned in 3, `%7.2f` a float with 2 decimals in 7
characters. Module 6 covers `printf` in depth.

### Requirements

1. Use `declare(strict_types=1);` and at least three constants (tax rate, threshold, shipping fee).
2. Store each item's name, price and quantity in variables and compute each line total.
3. Read the coupon with `??` so a missing key means 0.
4. Decide the shipping fee with the ternary operator.
5. Round the tax to two decimals with `round()` before adding it to the total.
6. Print the receipt exactly in the format shown, using `printf` for alignment.
7. Use no `if` statements (they come in Module 3); express every decision with operators.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct line totals and subtotal | 20 |
| Coupon read with ?? and applied correctly (also works when the key is removed) | 15 |
| Shipping decided with the ternary operator and constants | 15 |
| Tax computed on the right amount and rounded to 2 decimals | 15 |
| Output exactly matches the required format and alignment | 20 |
| Readable code: meaningful names, constants instead of magic numbers, strict types | 15 |

### Hints

- Compute everything first, then print: it keeps the calculation and the layout separate.
- Test the missing-coupon case by deleting the `coupon` key: the total must become 57.80.
- `round(3.512, 2)` gives 3.51.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: cart.php

```php
<?php
declare(strict_types=1);

const TAX_RATE = 0.08;
const FREE_SHIPPING_THRESHOLD = 50.0;
const SHIPPING_FEE = 4.99;

$item1Name = "Notebook";
$item1Price = 3.25;
$item1Qty = 4;
$item2Name = "Pen";
$item2Price = 1.10;
$item2Qty = 10;
$item3Name = "Backpack";
$item3Price = 24.90;
$item3Qty = 1;
$order = ["coupon" => 5.0];

$line1 = $item1Price * $item1Qty;
$line2 = $item2Price * $item2Qty;
$line3 = $item3Price * $item3Qty;
$subtotal = $line1 + $line2 + $line3;

$coupon = $order["coupon"] ?? 0.0;
$taxable = $subtotal - $coupon;
$tax = round($taxable * TAX_RATE, 2);
$shipping = $subtotal >= FREE_SHIPPING_THRESHOLD ? 0.0 : SHIPPING_FEE;
$total = $taxable + $tax + $shipping;

printf("%-10s %3d x %7.2f = %8.2f\n", $item1Name, $item1Qty, $item1Price, $line1);
printf("%-10s %3d x %7.2f = %8.2f\n", $item2Name, $item2Qty, $item2Price, $line2);
printf("%-10s %3d x %7.2f = %8.2f\n", $item3Name, $item3Qty, $item3Price, $line3);
printf("%-26s %8.2f\n", "Subtotal:", $subtotal);
printf("%-26s %8.2f\n", "Coupon:", -$coupon);
printf("%-26s %8.2f\n", "Tax (8%):", $tax);
printf("%-26s %8.2f\n", "Shipping:", $shipping);
printf("%-26s %8.2f\n", "Total:", $total);
```

Expected output:

```text
Notebook     4 x    3.25 =    13.00
Pen         10 x    1.10 =    11.00
Backpack     1 x   24.90 =    24.90
Subtotal:                     48.90
Coupon:                       -5.00
Tax (8%):                      3.51
Shipping:                      4.99
Total:                        52.40
```

- The three constants replace magic numbers and make the rules easy to change.
- Line totals and the subtotal (48.90) are computed before anything is printed.
- `$order["coupon"] ?? 0.0` gives 5.0 here and 0.0 if the key is removed.
- Tax is 8% of 43.90 = 3.512, rounded to 3.51 before it is added.
- The subtotal is below 50.00, so the ternary chooses the 4.99 fee.
- `%-26s` pads each label to 26 characters so all amounts line up under the line totals; `%` inside a
  `printf` format would start a conversion, but here it is only in an argument, so `Tax (8%):` prints as is.
