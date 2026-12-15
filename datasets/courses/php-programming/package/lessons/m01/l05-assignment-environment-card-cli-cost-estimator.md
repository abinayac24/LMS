## Learning objectives

- combine PHP constants, variables, `printf` formatting, and arithmetic cleanly inside a strict-typed CLI script,
- build aligned column output using `str_repeat` and `number_format`,
- follow PSR-12 conventions without closing `?>` tags.

## Design notes and edge cases

Write a standalone CLI PHP 8 script that acts as a **Cloud Hosting Cost Estimator**:
1. Define constants for hourly VM rate (`0.085`), hourly storage rate per GB (`0.002`), and monthly hours (`730`).
2. Calculate monthly compute cost, storage cost (`120` GB), subtotal, 18% GST/tax, and grand total cleanly.
3. Print an aligned receipt table showing every item, hourly/unit rate, hours/units, and formatted dollar total (`number_format(..., 2)`), plus your PHP runtime environment line (`PHP_MAJOR_VERSION . '.' . PHP_MINOR_VERSION`, `PHP_SAPI`).
4. Ensure clean zero-warning execution with `declare(strict_types=1);`.

## Submission checklist

Before you submit, run the script from a clean terminal using the exact command shown in the brief and compare the output with the examples line by line. Check that every requirement in the list is visible in your code, that unusual inputs (empty values, zero, very large numbers) either work or fail with a clear message, and that your variable names and comments would make sense to a colleague opening the file for the first time. Then read the reference solution only to compare design decisions, not to copy it.

## Assignment: Cloud hosting cost estimator CLI script

Create a strict-typed PHP 8 CLI script calculating and formatting a monthly cloud hosting cost breakdown.

### Requirements

1. Enable `declare(strict_types=1);` at the top and omit the trailing `?>` tag.
2. Use `const` for unit rates (`VM_HOURLY = 0.085`, `GB_HOURLY = 0.002`, `MONTH_HOURS = 730`, `TAX_RATE = 0.18`).
3. Compute VM cost, storage cost (`120` GB), tax, and grand total accurately.
4. Format aligned output cleanly using `printf` and `number_format(..., 2)`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Strict types & PSR-12 file structure | 20 |
| Accurate constants & arithmetic | 30 |
| Aligned printf & number_format receipt | 30 |
| Zero warnings & clean runtime info | 20 |

### Hints

- Multiply `$gbHours = $storageGb * MONTH_HOURS` before multiplying by `GB_HOURLY`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Cloud hosting cost estimator reference solution

```php
<?php
declare(strict_types=1);

const VM_HOURLY = 0.085;
const GB_HOURLY = 0.002;
const MONTH_HOURS = 730;
const TAX_RATE = 0.18;

$vmCount = 2;
$storageGb = 120;

$vmCost = $vmCount * VM_HOURLY * MONTH_HOURS;
$storageCost = $storageGb * GB_HOURLY * MONTH_HOURS;
$subtotal = $vmCost + $storageCost;
$tax = $subtotal * TAX_RATE;
$grandTotal = $subtotal + $tax;

$rule = str_repeat('=', 48) . "\n";
echo $rule;
printf("Cloud Cost Estimate (PHP %d.%d CLI)\n", PHP_MAJOR_VERSION, PHP_MINOR_VERSION);
echo $rule;
printf("%-26s %10s\n", "Item", "Monthly ($)");
echo str_repeat('-', 48) . "\n";
printf("%-26s %10s\n", "Compute (2 VMs x 730h)", number_format($vmCost, 2));
printf("%-26s %10s\n", "Storage (120 GB x 730h)", number_format($storageCost, 2));
printf("%-26s %10s\n", "Subtotal", number_format($subtotal, 2));
printf("%-26s %10s\n", "Tax (18%)", number_format($tax, 2));
echo str_repeat('-', 48) . "\n";
printf("%-26s %10s\n", "Grand Total", number_format($grandTotal, 2));
echo $rule;
```

Expected output:

```text
================================================
Cloud Cost Estimate (PHP 8.3 CLI)
================================================
Item                       Monthly ($)
------------------------------------------------
Compute (2 VMs x 730h)         124.10
Storage (120 GB x 730h)        175.20
Subtotal                       299.30
Tax (18%)                       53.87
------------------------------------------------
Grand Total                    353.17
================================================
```

- `number_format($val, 2)` aligns decimal output cleanly inside right-aligned `printf` `%10s` columns.
