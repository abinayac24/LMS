## Learning objectives

- Combine streaming CSV input, validation, aggregation and JSON output in one program.
- Handle bad input explicitly instead of ignoring it.

## Context

A shop exports its daily sales as a CSV file. Management wants a summary as JSON and a separate list of the rows that could not be processed. The script must work for a file of any size, so it reads the input as a stream and keeps only the totals in memory.

## Assignment: Sales report generator

Write a script that reads a CSV file of sales, validates every row, aggregates the valid rows and writes a JSON summary.

### Requirements

1. Input columns: `date` (YYYY-MM-DD), `product`, `quantity` (integer 1-1000) and `unit_price` (decimal above 0).
2. Use a generator that yields one validated row at a time and a separate list of `[line, reason]` rejects.
3. The summary contains: number of valid rows, total revenue, revenue per product (sorted by revenue descending) and the best day.
4. Write the summary with `json_encode(..., JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR)` and print the rejects.
5. Create the sample CSV in a temporary file inside the script and delete all temporary files at the end.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Streaming input with a generator | 20 |
| Validation and reject reporting | 25 |
| Correct aggregation and sorting | 25 |
| JSON output with error handling | 15 |
| Resource handling and clarity | 15 |

### Hints

- Validate the date with `DateTimeImmutable::createFromFormat('Y-m-d', $s)` and compare its formatted value with the input.
- Round money with `round($x, 2)` after summing.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Sales report reference solution

```php
<?php
declare(strict_types=1);

/** @return Generator<int, array{line:int, row:array<string,string>}> */
function rows(string $path): Generator
{
    $h = fopen($path, 'r');
    $header = fgetcsv($h, 0, ',', '"', '');
    $line = 1;
    while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
        $line++;
        yield ['line' => $line, 'row' => count($row) === count($header) ? array_combine($header, $row) : []];
    }
    fclose($h);
}

function problem(array $r): ?string
{
    if ($r === []) { return 'wrong number of columns'; }
    $d = DateTimeImmutable::createFromFormat('Y-m-d', $r['date']);
    if ($d === false || $d->format('Y-m-d') !== $r['date']) { return 'invalid date'; }
    if (trim($r['product']) === '') { return 'missing product'; }
    if (filter_var($r['quantity'], FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 1000]]) === false) { return 'invalid quantity'; }
    if (!is_numeric($r['unit_price']) || (float) $r['unit_price'] <= 0) { return 'invalid price'; }
    return null;
}

$path = tempnam(sys_get_temp_dir(), 'sales');
file_put_contents($path, implode("\n", [
    'date,product,quantity,unit_price',
    '2026-05-01,Pen,10,1.50',
    '2026-05-01,Book,2,12.00',
    '2026-05-02,Pen,5,1.50',
    '2026-02-30,Pen,1,1.50',
    '2026-05-02,Lamp,0,25.00',
    '2026-05-03,Book,3,12.00',
    '2026-05-03,,1,5.00',
    '2026-05-03,Lamp,1,abc',
    'broken,row',
]) . "\n");

$count = 0; $revenue = 0.0; $byProduct = []; $byDay = []; $rejects = [];
foreach (rows($path) as ['line' => $line, 'row' => $r]) {
    if (($why = problem($r)) !== null) { $rejects[] = [$line, $why]; continue; }
    $amount = (int) $r['quantity'] * (float) $r['unit_price'];
    $count++;
    $revenue += $amount;
    $byProduct[$r['product']] = ($byProduct[$r['product']] ?? 0) + $amount;
    $byDay[$r['date']] = ($byDay[$r['date']] ?? 0) + $amount;
}
arsort($byProduct);
arsort($byDay);

$summary = [
    'validRows' => $count,
    'revenue' => round($revenue, 2),
    'byProduct' => array_map(fn ($v) => round($v, 2), $byProduct),
    'bestDay' => ['date' => array_key_first($byDay), 'revenue' => round(reset($byDay), 2)],
];
echo json_encode($summary, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION), "\n";
foreach ($rejects as [$line, $why]) { echo "rejected line $line: $why\n"; }
unlink($path);
```

Expected output:

```text
{
    "validRows": 4,
    "revenue": 82.5,
    "byProduct": {
        "Book": 60.0,
        "Pen": 22.5
    },
    "bestDay": {
        "date": "2026-05-01",
        "revenue": 39.0
    }
}
rejected line 5: invalid date
rejected line 6: invalid quantity
rejected line 8: missing product
rejected line 9: invalid price
rejected line 10: wrong number of columns
```

Four of the nine data rows are valid. The other five are rejected with a reason: the impossible date (30 February), zero quantity, missing product, non-numeric price and the malformed row. Revenue per product is sorted from highest to lowest and the best day is the key with the highest total.
