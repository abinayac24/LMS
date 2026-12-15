"""PHP-101 Module 9: Files, streams, CSV and JSON."""

from h import A, C, L, MOD, Q, links

L1 = L("Reading and Writing Files Safely", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- read and write whole files with `file_get_contents` and `file_put_contents`,
- process large files line by line with `fopen`, `fgets` and `fclose`,
- append safely, lock files and clean up temporary files,
- prevent directory traversal when a path comes from user input.

## Whole-file functions

For small files the one-line functions are the clearest tools. `file_put_contents($path, $data)` creates or overwrites a file and returns the number of bytes written (or `false` on failure); with the flag `FILE_APPEND` it adds to the end, and `LOCK_EX` asks the operating system for an exclusive lock so two requests do not interleave their writes. `file_get_contents($path)` returns the whole content as a string, and `file($path, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES)` returns an array of lines. Always check for `false`: a missing file or a permission problem does not throw by default, it returns `false` and emits a warning.

## Streams with fopen

Reading a 2 GB log with `file_get_contents` would need 2 GB of memory. A **stream** processes the file piece by piece: `fopen($path, 'r')` returns a handle, `fgets($handle)` reads one line, `feof($handle)` tells whether the end was reached and `fclose($handle)` releases the handle. The mode string selects the behaviour: `r` read, `w` write (truncates), `a` append, `x` create and fail if the file exists, and `+` for read and write. Because PHP releases handles at the end of the script, forgetting `fclose` is rarely fatal, but closing explicitly keeps long-running scripts healthy.

## Paths and the file system

Use `__DIR__` for paths relative to the current script instead of relying on the working directory, `DIRECTORY_SEPARATOR` (or forward slashes, which work on Windows too) and `sys_get_temp_dir()` for scratch space. Useful helpers are `is_file`, `is_dir`, `file_exists`, `filesize`, `mkdir($dir, 0775, true)`, `unlink`, `rename`, `glob` and `pathinfo`. `tempnam()` creates a uniquely named temporary file that no other process can accidentally reuse.

## Directory traversal

If a path is built from user input (`"uploads/" . $_GET['file']`), a value such as `../../etc/passwd` escapes the intended folder. Defend with an allow list of names, or resolve the path with `realpath()` and check that the result still starts with the permitted base directory. Never trust file names supplied by a client, including the names of uploaded files, and keep uploads outside the web root or serve them through a script that checks permissions.
""", code=[
    C("Write, append and read a text file", r"""
<?php
declare(strict_types=1);

$path = tempnam(sys_get_temp_dir(), 'php101');
$written = file_put_contents($path, "first line\nsecond line\n", LOCK_EX);
file_put_contents($path, "third line\n", FILE_APPEND | LOCK_EX);

echo "bytes written first: $written\n";
echo 'size now: ', filesize($path), " bytes\n";
echo file_get_contents($path);

$lines = file($path, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
echo count($lines), ' lines; last = ', end($lines), "\n";

var_dump(@file_get_contents($path . '.missing'));
unlink($path);
var_dump(file_exists($path));
""", r"""
bytes written first: 23
size now: 34 bytes
first line
second line
third line
3 lines; last = third line
bool(false)
bool(false)
""", "`LOCK_EX` guards against concurrent writers. The `@` suppresses the warning for the deliberate missing file so the example shows the `false` result; in real code check the return value instead of silencing errors."),
    C("Streaming a file line by line", r"""
<?php
declare(strict_types=1);

$path = tempnam(sys_get_temp_dir(), 'log');
file_put_contents($path, "INFO start\nERROR disk full\nINFO retry\nERROR timeout\nINFO done\n");

$handle = fopen($path, 'r');
if ($handle === false) {
    exit("cannot open\n");
}
$errors = 0;
$lineNo = 0;
while (($line = fgets($handle)) !== false) {
    $lineNo++;
    if (str_starts_with($line, 'ERROR')) {
        $errors++;
        echo "line $lineNo: ", rtrim($line), "\n";
    }
}
fclose($handle);
unlink($path);
echo "$errors error lines out of $lineNo\n";
""", r"""
line 2: ERROR disk full
line 4: ERROR timeout
2 error lines out of 5
""", "Only one line is held in memory at a time, so the same code works for a file of any size. `fgets` returns `false` at the end of the file; compare with `!== false` so an empty last line is not mistaken for the end."),
    C("Blocking directory traversal with realpath", r"""
<?php
declare(strict_types=1);

function safe_path(string $baseDir, string $userFile): ?string
{
    $base = realpath($baseDir);
    $full = realpath($baseDir . DIRECTORY_SEPARATOR . $userFile);
    if ($base === false || $full === false) { return null; }
    return str_starts_with($full, $base . DIRECTORY_SEPARATOR) ? $full : null;
}

$base = sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'safe_demo';
mkdir($base, 0775, true);
file_put_contents($base . '/report.txt', 'ok');

var_dump(safe_path($base, 'report.txt') !== null);
var_dump(safe_path($base, '../' . basename($base) . '/report.txt') !== null);   // resolves back inside
var_dump(safe_path($base, '../../../etc/passwd'));
var_dump(safe_path($base, 'missing.txt'));

unlink($base . '/report.txt');
rmdir($base);
""", r"""
bool(true)
bool(true)
NULL
NULL
""", "`realpath` resolves `..` segments and symbolic links and returns `false` for names that do not exist. The prefix check then proves that the result is still inside the allowed folder. A path that escapes, or does not exist, returns `null`."),
], after=r"""
## Common mistakes

- Not checking for `false` after `fopen`, `file_get_contents` or `file_put_contents`.
- Reading a huge file into memory with `file()` or `file_get_contents`.
- Using `w` mode when `a` was intended and erasing the file.
- Building paths from user input without checking the result.
- Relying on the current working directory instead of `__DIR__`.
- Forgetting file locking when several requests write the same file.
""", links=links("filesystem", "file_put", "security"))

L2 = L("Working with CSV Files", 40, r"""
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
""", code=[
    C("fputcsv and fgetcsv with tricky values", r"""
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
""", r'''
id,name,note
1,"Lee, Ann","says ""hello"""
2,Ravi,"two
lines"
---
1 | Lee, Ann | says "hello"
2 | Ravi | two\nlines
''', "`fputcsv` quotes the fields that need it (commas, quotes and newlines) and doubles embedded quotes. `fgetcsv` reverses this exactly, so the values round-trip unchanged."),
    C("A generator that streams CSV rows as records", r"""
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
""", r"""
PEN x10 = 15.00
BOOK x2 = 24.00
total 39.00
""", "The blank line and the malformed `BROKEN,2` line are skipped. Only one row exists in memory at a time, and `finally` closes the file whether or not the loop ran to the end."),
    C("Neutralising spreadsheet formulas in an export", r"""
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
""", r"""
name,comment
Meera,Great!
"'=HYPERLINK(""http://evil.example"",""click"")","'+1 555 0100"
'@SUM(A1:A9),note
""", "Writing to `php://output` sends the CSV straight to the response (or the console here). Cells that begin with a formula character are prefixed with a quote so a spreadsheet shows them as text."),
], after=r"""
## Common mistakes

- Parsing CSV with `explode(',')`.
- Ignoring the delimiter when the file comes from a locale that uses `;`.
- Loading a whole file into an array when a generator would do.
- Assuming every row has as many fields as the header.
- Exporting unfiltered user text that starts with `=`, `+`, `-` or `@`.
""", links=links("fgetcsv", "splfile", "generators"))

L3 = L("JSON: Encoding, Decoding and Error Handling", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- convert PHP arrays and objects to JSON and back with `json_encode` and `json_decode`,
- choose the right flags for readable, safe and exact output,
- handle invalid JSON with `JSON_THROW_ON_ERROR`,
- control how your own objects are serialised with `JsonSerializable`.

## What JSON is

**JSON** is a text format for structured data: objects (`{"a": 1}`), arrays, strings, numbers, booleans and `null`. It is the lingua franca of web APIs, configuration files and browser/server communication. PHP maps JSON objects to associative arrays (when you pass `true` as the second argument of `json_decode`) or to `stdClass` objects, JSON arrays to lists, and numbers to `int` or `float`.

## Encoding

`json_encode($value, $flags)` returns a string. Flags worth knowing: `JSON_PRETTY_PRINT` for readable output, `JSON_UNESCAPED_UNICODE` and `JSON_UNESCAPED_SLASHES` for compact human-readable text, `JSON_PRESERVE_ZERO_FRACTION` so `1.0` stays `1.0`, `JSON_THROW_ON_ERROR` to raise `JsonException` instead of returning `false`, and the `JSON_HEX_*` family when the output is embedded in HTML. A PHP **list** (keys 0..n-1) becomes a JSON array and any other array becomes an object, so an empty array is always `[]`; use `new stdClass()` or `JSON_FORCE_OBJECT` when you need `{}`. Floats follow the `serialize_precision` setting, which is `-1` by default and gives the shortest exact representation.

## Decoding and errors

`json_decode($json, true, 512, JSON_THROW_ON_ERROR)` returns an associative array or throws. Without that flag a syntax error returns `null`, which is indistinguishable from the valid JSON text `null` unless you check `json_last_error()`. Always use the throwing flag and catch `JsonException` at the boundary where untrusted JSON enters the program. Large integers beyond `PHP_INT_MAX` become floats unless you pass `JSON_BIGINT_AS_STRING`. After decoding, **validate the shape**: the client controls every key, type and nesting level.

## JsonSerializable

An object is encoded by its public properties. To control the output (hide fields, rename keys, format dates) implement `JsonSerializable::jsonSerialize()` and return the array to be encoded. This keeps the serialisation rules with the class instead of scattering them across controllers.
""", code=[
    C("Encoding with flags and decoding to arrays", r"""
<?php
declare(strict_types=1);

$product = ['id' => 7, 'name' => 'Café mug', 'price' => 12.0, 'tags' => ['kitchen', 'gift'], 'dims' => null, 'meta' => []];
echo json_encode($product), "\n";
echo json_encode($product, JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION), "\n";
echo json_encode(['a' => 1, 'b' => [1, 2]], JSON_PRETTY_PRINT), "\n";

$json = '{"id": 7, "name": "Mug", "tags": ["a", "b"], "size": {"w": 8.5, "h": 10}}';
$data = json_decode($json, true, 512, JSON_THROW_ON_ERROR);
echo $data['name'], ' ', $data['tags'][1], ' ', $data['size']['w'], "\n";
var_dump($data['size']['h']);
""", r"""
{"id":7,"name":"Caf\u00e9 mug","price":12,"tags":["kitchen","gift"],"dims":null,"meta":[]}
{"id":7,"name":"Café mug","price":12.0,"tags":["kitchen","gift"],"dims":null,"meta":[]}
{
    "a": 1,
    "b": [
        1,
        2
    ]
}
Mug b 8.5
int(10)
""", "Without `JSON_UNESCAPED_UNICODE` the `é` is written as `\\u00e9`. The empty array `meta` becomes `[]`. Decoding with `true` yields nested arrays; whole numbers become `int` and decimals `float`."),
    C("Handling invalid JSON", r"""
<?php
declare(strict_types=1);

function parse(string $text): array
{
    try {
        $data = json_decode($text, true, 512, JSON_THROW_ON_ERROR);
    } catch (JsonException $e) {
        return ['error' => $e->getMessage()];
    }
    return is_array($data) ? $data : ['error' => 'Top level must be an object or array'];
}

print_r(parse('{"ok": true}'));
print_r(parse('{"ok": tru}'));
print_r(parse('{"a": 1,}'));
print_r(parse('"just a string"'));
var_dump(json_decode('null'), json_decode('{bad'));
""", r"""
Array
(
    [ok] => 1
)
Array
(
    [error] => Syntax error
)
Array
(
    [error] => Syntax error
)
Array
(
    [error] => Top level must be an object or array
)
NULL
NULL
""", "With the throwing flag each syntax problem becomes a `JsonException` you can handle. The last line shows the ambiguity of the default mode: valid `null` and an invalid document both give `null`."),
    C("JsonSerializable controls the output", r"""
<?php
declare(strict_types=1);

final class User implements JsonSerializable
{
    public function __construct(
        private int $id,
        private string $name,
        private string $passwordHash,
        private DateTimeImmutable $createdAt,
    ) {}

    public function jsonSerialize(): array
    {
        return [
            'id' => $this->id,
            'name' => $this->name,
            'createdAt' => $this->createdAt->format('Y-m-d'),
        ];   // the password hash is deliberately left out
    }
}

$users = [new User(1, 'Asha', '$2y$10$hash', new DateTimeImmutable('2026-03-05')), new User(2, 'Ravi', '$2y$10$other', new DateTimeImmutable('2026-04-17'))];
echo json_encode(['users' => $users], JSON_PRETTY_PRINT), "\n";
""", r"""
{
    "users": [
        {
            "id": 1,
            "name": "Asha",
            "createdAt": "2026-03-05"
        },
        {
            "id": 2,
            "name": "Ravi",
            "createdAt": "2026-04-17"
        }
    ]
}
""", "`json_encode` calls `jsonSerialize()` for each object. The sensitive hash never appears, and the date is formatted as a plain string chosen by the class."),
], after=r"""
## Common mistakes

- Using `json_decode` without checking for errors.
- Treating the decoded structure as trusted and well-formed.
- Expecting an empty array to become `{}`.
- Encoding invalid UTF-8 (this fails; `JSON_INVALID_UTF8_SUBSTITUTE` can help).
- Exposing private data because the object's public properties are encoded automatically.
""", links=links("json", "json_encode", "json_decode"))

practice = L("Practice: Files, CSV and JSON Exercises", 60, r"""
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
""", code=[
    C("B1/B2 solution", r"""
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
""", r"""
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
""", "Blank and whitespace-only lines are not counted. A missing settings file is treated as 'no settings', while a corrupt one would throw a `JsonException`, which is the right place to fail loudly."),
    C("I1/I2 solution", r"""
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
""", r"""
[{"id":"1","name":"Asha"},{"id":"3","name":"Ravi"}]
Array
(
    [the] => 3
    [and] => 2
    [bird] => 1
    [cat] => 1
    [dog] => 1
)
""", "The row `2` has too few fields and is dropped. Words are counted case-insensitively; ties are broken alphabetically by comparing `[count descending, word ascending]` arrays with `<=>`."),
    C("A1 solution: orders grouped by customer", r"""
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
""", r"""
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
""", "The generator keeps memory constant while the report array grows only with the number of customers. `round(..., 2)` avoids long floating-point tails such as 15.500000000000002."),
    C("Scenario solution: supplier import with rejects", r"""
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
""", r"""
[{"sku":"A1","name":"Pen","price":1.5},{"sku":"C3","name":"Tape","price":0.99}]
line,reason
3,"empty SKU"
4,"price is not a number"
2 accepted, 2 rejected
""", "Line numbers count the header as line 1. Each rejected row is recorded with a reason, so the supplier can correct the file."),
])

quiz = L("Quiz: Files, CSV and JSON", 20, r"""
## Learning objectives

- Check your understanding of file handling, CSV parsing and JSON decoding.
- Explain which tool to use for small files, large files and untrusted data.
""", quiz=[
    Q("mcq", "Which approach keeps memory use constant for a 5 GB log file?", 2,
      "Streaming with `fopen` and `fgets` holds one line at a time.",
      options=["file_get_contents", "file()", "fopen with fgets in a loop", "json_decode"]),
    Q("truefalse", "`json_decode('{bad')` throws an exception by default.", False,
      "Without `JSON_THROW_ON_ERROR` it silently returns `null`."),
    Q("mcq", "What does `fopen($p, 'w')` do to an existing file?", 1,
      "Mode `w` truncates the file to zero length.",
      options=["Appends to it", "Truncates it", "Fails if it exists", "Opens it read-only"]),
    Q("multi", "Which are good defences against directory traversal?", [0, 2],
      "Resolving the real path and checking the prefix, or accepting only names from an allow list, both work. Removing `../` with `str_replace` can be bypassed (`....//`), and checking the extension does not restrict the folder.",
      options=["realpath + prefix check", "str_replace('../', '', $name)", "An allow list of file names", "Checking the file extension"]),
    Q("fill", "To make `json_decode` return associative arrays pass `___` as the second argument.", "true",
      "`json_decode($json, true)` returns arrays instead of `stdClass` objects."),
    Q("debug", "A CSV importer uses `explode(',', $line)` and breaks on the value `\"Lee, Ann\"`. What is the fix?", "Use `fgetcsv` (or `str_getcsv`), which understands quoted fields.",
      "Quoted commas are part of the value, which `explode` cannot know."),
    Q("short", "Why prefix export cells that start with `=` with a quote?", "A spreadsheet would execute them as formulas (formula injection); the quote makes them plain text.",
      "Untrusted data in an export can attack the person opening it."),
    Q("output", "What does `echo json_encode([]);` print?", "[]",
      "An empty PHP array is always encoded as a JSON array; use `new stdClass()` for `{}`."),
    Q("truefalse", "Implementing `JsonSerializable` lets a class hide private fields from `json_encode`.", True,
      "`jsonSerialize()` returns exactly the data that should be encoded."),
])

assignment = L("Assignment: Sales Report Generator", 60, r"""
## Learning objectives

- Combine streaming CSV input, validation, aggregation and JSON output in one program.
- Handle bad input explicitly instead of ignoring it.

## Context

A shop exports its daily sales as a CSV file. Management wants a summary as JSON and a separate list of the rows that could not be processed. The script must work for a file of any size, so it reads the input as a stream and keeps only the totals in memory.
""", assignment=A(
    "Sales report generator",
    r"""
Write a script that reads a CSV file of sales, validates every row, aggregates the valid rows and writes a JSON summary.
""",
    [
        "Input columns: `date` (YYYY-MM-DD), `product`, `quantity` (integer 1-1000) and `unit_price` (decimal above 0).",
        "Use a generator that yields one validated row at a time and a separate list of `[line, reason]` rejects.",
        "The summary contains: number of valid rows, total revenue, revenue per product (sorted by revenue descending) and the best day.",
        "Write the summary with `json_encode(..., JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR)` and print the rejects.",
        "Create the sample CSV in a temporary file inside the script and delete all temporary files at the end.",
    ],
    [("Streaming input with a generator", 20), ("Validation and reject reporting", 25), ("Correct aggregation and sorting", 25),
     ("JSON output with error handling", 15), ("Resource handling and clarity", 15)],
    ["Validate the date with `DateTimeImmutable::createFromFormat('Y-m-d', $s)` and compare its formatted value with the input.",
     "Round money with `round($x, 2)` after summing."],
    C("Sales report reference solution", r"""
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
""", r"""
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
""", "Four of the nine data rows are valid. The other five are rejected with a reason: the impossible date (30 February), zero quantity, missing product, non-numeric price and the malformed row. Revenue per product is sorted from highest to lowest and the best day is the key with the highest total."),
))

MODULE = MOD("Files, Streams, CSV and JSON",
             "Reading and writing files safely, streaming large files, CSV import and export, and JSON encoding and decoding with proper error handling.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="Files and data formats",
             concepts_desc="File handling, CSV and JSON with runnable examples.")
