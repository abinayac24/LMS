## Learning objectives

By the end of this lesson you will be able to:

- write CSV rows correctly with `fputcsv`, including values that contain commas and quotes,
- read CSV with `fgetcsv` and turn rows into associative arrays using the header line,
- stream a large CSV with a generator so memory use stays constant,
- protect exports against spreadsheet formula injection.

## Why not explode(',')

A CSV file looks simple, but real data contains commas, quotes and line breaks inside values (`"Lee, Ann"`, `He said ""hi""`). Splitting lines on commas breaks these cases. PHP's `fgetcsv` and `fputcsv` implement the quoting rules for you, including a configurable delimiter (`;` is common in locales that use the decimal comma), enclosure and escape character. Specify them explicitly and pass an empty string as the escape parameter (`''`) to follow RFC 4180 and avoid the legacy backslash escape behaviour.

## Reading with a header

Read the first row as the column names and combine it with each following row using `array_combine($header, $row)`. Check that the row has the same number of fields as the header, because malformed rows are common in files exported by hand. A blank line produces `[null]`, which should be skipped.

## Memory and generators

A generator (`yield`) produces one row at a time, so an importer can process a million rows with a few kilobytes of memory. The caller uses a normal `foreach` and the file handle is closed in a `finally` block when the loop ends or is abandoned.

## Exporting safely

A cell starting with `=`, `+`, `-` or `@` is interpreted as a formula by spreadsheet programs, so a customer name such as `=HYPERLINK(...)` in an export can attack whoever opens the file. Prefix such values with a single quote or a tab before writing them. Also send the right HTTP headers when streaming a download (`Content-Type: text/csv; charset=utf-8` and `Content-Disposition: attachment`), and write to `php://output` instead of a temporary file.

## SplFileObject

`SplFileObject` is an object-oriented wrapper with CSV helpers (`setFlags(SplFileObject::READ_CSV | SplFileObject::SKIP_EMPTY | SplFileObject::READ_AHEAD | SplFileObject::DROP_NEW_LINE)`) and is convenient when you want to iterate rows in a `foreach`.

#### Example: fputcsv and fgetcsv with tricky values

```php
<?php
declare(strict_types=1);

$path = tempnam(sys_get_temp_dir(), 'csv');
$out = fopen($path, 'w');
fputcsv($out, ['id', 'name', 'note'], ',', '"', '');
fputcsv($out, [1, 'Lee, Ann', 'says "hello"'], ',', '"', '');
fputcsv($out, [2, 'Ravi', "two\nlines"], ',', '"', '');
fclose($out);

echo file_get_contents($path), "---\n";

$in = fopen($path, 'r');
$header = fgetcsv($in, 0, ',', '"', '');
while (($row = fgetcsv($in, 0, ',', '"', '')) !== false) {
    $record = array_combine($header, $row);
    echo $record['id'], ' | ', $record['name'], ' | ', str_replace("\n", '\n', $record['note']), "\n";
}
fclose($in);
unlink($path);
```

Expected output:

```text
id,name,note
1,"Lee, Ann","says ""hello"""
2,Ravi,"two
lines"
---
1 | Lee, Ann | says "hello"
2 | Ravi | two\nlines
```

`fputcsv` quotes the fields that need it (commas, quotes and newlines) and doubles embedded quotes. `fgetcsv` reverses this exactly, so the values round-trip unchanged.

#### Example: A generator that streams CSV rows as records

```php
<?php
declare(strict_types=1);

/** @return Generator<int, array<string,string>> */
function read_records(string $path): Generator
{
    $h = fopen($path, 'r');
    if ($h === false) { throw new RuntimeException("Cannot open $path"); }
    try {
        $header = fgetcsv($h, 0, ',', '"', '');
        while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
            if ($row === [null] || count($row) !== count($header)) { continue; }   // skip blank or malformed rows
            yield array_combine($header, $row);
        }
    } finally {
        fclose($h);
    }
}

$path = tempnam(sys_get_temp_dir(), 'orders');
file_put_contents($path, "sku,qty,price\nPEN,10,1.50\n\nBROKEN,2\nBOOK,2,12.00\n");

$total = 0.0;
foreach (read_records($path) as $i => $r) {
    $line = (int) $r['qty'] * (float) $r['price'];
    $total += $line;
    printf("%s x%d = %.2f\n", $r['sku'], $r['qty'], $line);
}
printf("total %.2f\n", $total);
unlink($path);
```

Expected output:

```text
PEN x10 = 15.00
BOOK x2 = 24.00
total 39.00
```

The blank line and the malformed `BROKEN,2` line are skipped. Only one row exists in memory at a time, and `finally` closes the file whether or not the loop ran to the end.

#### Example: Neutralising spreadsheet formulas in an export

```php
<?php
declare(strict_types=1);

function csv_cell(string $value): string
{
    return preg_match('/^[=+\-@\t\r]/', $value) === 1 ? "'" . $value : $value;
}

$rows = [['name', 'comment'], ['Meera', 'Great!'], ['=HYPERLINK("http://evil.example","click")', '+1 555 0100'], ['@SUM(A1:A9)', 'note']];
$out = fopen('php://output', 'w');
foreach ($rows as $row) {
    fputcsv($out, array_map('csv_cell', $row), ',', '"', '');
}
fclose($out);
```

Expected output:

```text
name,comment
Meera,Great!
"'=HYPERLINK(""http://evil.example"",""click"")","'+1 555 0100"
'@SUM(A1:A9),note
```

Writing to `php://output` sends the CSV straight to the response (or the console here). Cells that begin with a formula character are prefixed with a quote so a spreadsheet shows them as text.

## Common mistakes

- Parsing CSV with `explode(',')`.
- Ignoring the delimiter when the file comes from a locale that uses `;`.
- Loading a whole file into an array when a generator would do.
- Assuming every row has as many fields as the header.
- Exporting unfiltered user text that starts with `=`, `+`, `-` or `@`.
