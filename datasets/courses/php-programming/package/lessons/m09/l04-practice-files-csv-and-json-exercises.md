## Learning objectives

- Apply file, CSV and JSON techniques to realistic data-handling tasks.
- Recognise typical failures (missing files, malformed rows, invalid JSON) and handle them.

## Beginner

**B1.** Write `count_lines(string $path): int` that returns the number of non-empty lines, or `-1` when the file cannot be opened.

**B2.** Write `save_json(string $path, array $data): bool` and `load_json(string $path): array` for a settings file; `load_json` returns an empty array when the file is missing.

## Intermediate

**I1.** Write `csv_to_records(string $path): array` returning associative arrays and ignoring malformed rows.

**I2.** Write `word_frequencies(string $path): array` returning words and counts sorted by count (descending) and then alphabetically.

## Advanced

**A1.** Convert a CSV of orders to a JSON report grouped by customer with a total per customer, streaming the input with a generator.

## Debugging exercise

```php
$data = json_decode(file_get_contents('config.json'));
echo $data['debug'];
```

**What is wrong?** Without `true` as the second argument `json_decode` returns an object, so array access fails with an error. In addition there is no error handling: a missing file or invalid JSON gives `false` or `null`. Use `json_decode($text, true, 512, JSON_THROW_ON_ERROR)` inside a `try`.

## Real-world scenario: nightly import

A supplier sends `products.csv`. Rows with a non-numeric price or an empty SKU must be rejected and written to `rejects.csv` with the reason; good rows are written to `products.json`. Report how many rows went where.

#### Example: B1/B2 solution

```php
<?php
declare(strict_types=1);

function count_lines(string $path): int
{
    $h = @fopen($path, 'r');
    if ($h === false) { return -1; }
    $n = 0;
    while (($line = fgets($h)) !== false) {
        if (trim($line) !== '') { $n++; }
    }
    fclose($h);
    return $n;
}

function save_json(string $path, array $data): bool
{
    return file_put_contents($path, json_encode($data, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR), LOCK_EX) !== false;
}

function load_json(string $path): array
{
    if (!is_file($path)) { return []; }
    return json_decode(file_get_contents($path), true, 512, JSON_THROW_ON_ERROR);
}

$p = tempnam(sys_get_temp_dir(), 'set');
file_put_contents($p, "a\n\nb\n  \nc\n");
echo count_lines($p), ' ', count_lines($p . '.nope'), "\n";
var_dump(save_json($p, ['debug' => true, 'retries' => 3]));
print_r(load_json($p));
print_r(load_json($p . '.nope'));
unlink($p);
```

Expected output:

```text
3 -1
bool(true)
Array
(
    [debug] => 1
    [retries] => 3
)
Array
(
)
```

Blank and whitespace-only lines are not counted. A missing settings file is treated as 'no settings', while a corrupt one would throw a `JsonException`, which is the right place to fail loudly.

#### Example: I1/I2 solution

```php
<?php
declare(strict_types=1);

function csv_to_records(string $path): array
{
    $h = fopen($path, 'r');
    $header = fgetcsv($h, 0, ',', '"', '');
    $out = [];
    while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
        if (count($row) === count($header)) { $out[] = array_combine($header, $row); }
    }
    fclose($h);
    return $out;
}

function word_frequencies(string $path): array
{
    $words = preg_split('/[^a-z]+/', strtolower(file_get_contents($path)), -1, PREG_SPLIT_NO_EMPTY);
    $counts = array_count_values($words);
    uksort($counts, fn (string $a, string $b) => [$counts[$b], $a] <=> [$counts[$a], $b]);
    return $counts;
}

$p = tempnam(sys_get_temp_dir(), 'csv');
file_put_contents($p, "id,name\n1,Asha\n2\n3,Ravi\n");
echo json_encode(csv_to_records($p)), "\n";
file_put_contents($p, "the cat and the dog and THE bird");
print_r(word_frequencies($p));
unlink($p);
```

Expected output:

```text
[{"id":"1","name":"Asha"},{"id":"3","name":"Ravi"}]
Array
(
    [the] => 3
    [and] => 2
    [bird] => 1
    [cat] => 1
    [dog] => 1
)
```

The row `2` has too few fields and is dropped. Words are counted case-insensitively; ties are broken alphabetically by comparing `[count descending, word ascending]` arrays with `<=>`.

#### Example: A1 solution: orders grouped by customer

```php
<?php
declare(strict_types=1);

function read_rows(string $path): Generator
{
    $h = fopen($path, 'r');
    $header = fgetcsv($h, 0, ',', '"', '');
    while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
        if (count($row) === count($header)) { yield array_combine($header, $row); }
    }
    fclose($h);
}

$p = tempnam(sys_get_temp_dir(), 'ord');
file_put_contents($p, "customer,item,amount\nAsha,Pen,3.50\nRavi,Book,12.00\nAsha,Book,12.00\nMeera,Pen,1.75\nRavi,Pen,3.50\n");

$report = [];
foreach (read_rows($p) as $r) {
    $report[$r['customer']]['orders'] = ($report[$r['customer']]['orders'] ?? 0) + 1;
    $report[$r['customer']]['total'] = round(($report[$r['customer']]['total'] ?? 0) + (float) $r['amount'], 2);
}
ksort($report);
echo json_encode($report, JSON_PRETTY_PRINT | JSON_PRESERVE_ZERO_FRACTION), "\n";
unlink($p);
```

Expected output:

```text
{
    "Asha": {
        "orders": 2,
        "total": 15.5
    },
    "Meera": {
        "orders": 1,
        "total": 1.75
    },
    "Ravi": {
        "orders": 2,
        "total": 15.5
    }
}
```

The generator keeps memory constant while the report array grows only with the number of customers. `round(..., 2)` avoids long floating-point tails such as 15.500000000000002.

#### Example: Scenario solution: supplier import with rejects

```php
<?php
declare(strict_types=1);

$in = tempnam(sys_get_temp_dir(), 'in');
file_put_contents($in, "sku,name,price\nA1,Pen,1.50\n,Marker,2.00\nB2,Book,abc\nC3,Tape,0.99\n");

$good = [];
$rejectsPath = tempnam(sys_get_temp_dir(), 'rej');
$rej = fopen($rejectsPath, 'w');
fputcsv($rej, ['line', 'reason'], ',', '"', '');

$h = fopen($in, 'r');
$header = fgetcsv($h, 0, ',', '"', '');
$line = 1;
while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
    $line++;
    $r = array_combine($header, $row);
    if ($r['sku'] === '') {
        fputcsv($rej, [$line, 'empty SKU'], ',', '"', '');
    } elseif (!is_numeric($r['price'])) {
        fputcsv($rej, [$line, 'price is not a number'], ',', '"', '');
    } else {
        $good[] = ['sku' => $r['sku'], 'name' => $r['name'], 'price' => (float) $r['price']];
    }
}
fclose($h);
fclose($rej);

echo json_encode($good), "\n";
echo file_get_contents($rejectsPath);
printf("%d accepted, %d rejected\n", count($good), count(file($rejectsPath)) - 1);
unlink($in);
unlink($rejectsPath);
```

Expected output:

```text
[{"sku":"A1","name":"Pen","price":1.5},{"sku":"C3","name":"Tape","price":0.99}]
line,reason
3,"empty SKU"
4,"price is not a number"
2 accepted, 2 rejected
```

Line numbers count the header as line 1. Each rejected row is recorded with a reason, so the supplier can correct the file.
