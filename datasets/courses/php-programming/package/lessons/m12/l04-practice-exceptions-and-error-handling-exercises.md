## Learning objectives

- Design, throw and handle exceptions in realistic scenarios.
- Distinguish situations that call for exceptions from those that call for return values.

## Beginner

**B1.** Write `safe_divide(float $a, float $b): float` that throws `DivisionByZeroError` for a zero divisor. Catch it and print a friendly message.

**B2.** Write `parse_age(string $s): int` that throws `InvalidArgumentException` unless the text is an integer from 0 to 150.

## Intermediate

**I1.** Create `ValidationException` that stores an array of field errors and a `errors()` method, and a function that throws it for a bad form.

**I2.** Write `retry(callable $fn, int $times): mixed` that calls `$fn` until it succeeds, rethrowing the last exception when all attempts fail.

## Advanced

**A1.** Write a `transaction(callable $work)` helper that runs `$work`, calls a `commit()` on success and a `rollback()` on any `Throwable`, always runs a `release()` cleanup in `finally`, and rethrows after the rollback.

## Debugging exercise

```php
try {
    $user = findUser($id);
} catch (Exception $e) {
    // nothing
}
echo $user->name;
```

**What is wrong?** The empty `catch` hides the failure, `$user` is undefined or `null` afterwards, and the next line fails with a confusing error. Either handle the failure (log, return a fallback or an error response) or do not catch it here; let it propagate to a handler that can respond properly.

## Real-world scenario: file import with partial failures

An importer reads many records; one bad record must not stop the others. Collect the failures, continue, and at the end throw a single `ImportFailed` exception that carries all the row errors if any occurred.

#### Example: B1/B2 solution

```php
<?php
declare(strict_types=1);

function safe_divide(float $a, float $b): float
{
    if ($b == 0.0) {
        throw new DivisionByZeroError('Cannot divide by zero');
    }
    return $a / $b;
}

function parse_age(string $s): int
{
    $age = filter_var($s, FILTER_VALIDATE_INT, ['options' => ['min_range' => 0, 'max_range' => 150]]);
    if ($age === false) {
        throw new InvalidArgumentException("'$s' is not an age from 0 to 150");
    }
    return $age;
}

try {
    echo safe_divide(9, 3), "\n";
    echo safe_divide(1, 0), "\n";
} catch (DivisionByZeroError $e) {
    echo 'friendly message: ', $e->getMessage(), "\n";
}
foreach (['42', '0', '-3', '200', 'abc', ''] as $s) {
    try {
        echo parse_age($s), "\n";
    } catch (InvalidArgumentException $e) {
        echo $e->getMessage(), "\n";
    }
}
```

Expected output:

```text
3
friendly message: Cannot divide by zero
42
0
'-3' is not an age from 0 to 150
'200' is not an age from 0 to 150
'abc' is not an age from 0 to 150
'' is not an age from 0 to 150
```

Valid ages return normally; everything else raises the same exception type with the offending text in the message.

#### Example: I1/I2 solution

```php
<?php
declare(strict_types=1);

final class ValidationException extends InvalidArgumentException
{
    /** @param array<string,string> $errors */
    public function __construct(private array $errors)
    {
        parent::__construct('Validation failed for: ' . implode(', ', array_keys($errors)));
    }
    public function errors(): array { return $this->errors; }
}

function check_signup(array $in): void
{
    $errors = [];
    if (strlen((string) ($in['name'] ?? '')) < 2) { $errors['name'] = 'too short'; }
    if (!filter_var($in['email'] ?? '', FILTER_VALIDATE_EMAIL)) { $errors['email'] = 'invalid'; }
    if ($errors !== []) { throw new ValidationException($errors); }
}

function retry(callable $fn, int $times): mixed
{
    $last = null;
    for ($attempt = 1; $attempt <= $times; $attempt++) {
        try {
            return $fn($attempt);
        } catch (Throwable $e) {
            $last = $e;
            echo "attempt $attempt failed: {$e->getMessage()}\n";
        }
    }
    throw $last;
}

try {
    check_signup(['name' => 'A', 'email' => 'nope']);
} catch (ValidationException $e) {
    echo $e->getMessage(), ' ', json_encode($e->errors()), "\n";
}

echo retry(fn (int $n) => $n < 3 ? throw new RuntimeException('not yet') : "success on $n", 5), "\n";
try {
    retry(fn () => throw new RuntimeException('always fails'), 2);
} catch (RuntimeException $e) {
    echo 'gave up: ', $e->getMessage(), "\n";
}
```

Expected output:

```text
Validation failed for: name, email {"name":"too short","email":"invalid"}
attempt 1 failed: not yet
attempt 2 failed: not yet
success on 3
attempt 1 failed: always fails
attempt 2 failed: always fails
gave up: always fails
```

The validation exception carries structured errors for the caller. `retry` rethrows the last exception once the attempts are used up.

#### Example: A1 solution: transaction helper

```php
<?php
declare(strict_types=1);

final class Connection
{
    public array $log = [];
    public function begin(): void { $this->log[] = 'begin'; }
    public function commit(): void { $this->log[] = 'commit'; }
    public function rollback(): void { $this->log[] = 'rollback'; }
    public function release(): void { $this->log[] = 'release'; }
}

function transaction(Connection $c, callable $work): mixed
{
    $c->begin();
    try {
        $result = $work();
        $c->commit();
        return $result;
    } catch (Throwable $e) {
        $c->rollback();
        throw $e;
    } finally {
        $c->release();
    }
}

$c = new Connection();
echo transaction($c, fn () => 'saved'), ' -> ', implode(',', $c->log), "\n";

$c2 = new Connection();
try {
    transaction($c2, fn () => throw new RuntimeException('constraint violated'));
} catch (RuntimeException $e) {
    echo $e->getMessage(), ' -> ', implode(',', $c2->log), "\n";
}
```

Expected output:

```text
saved -> begin,commit,release
constraint violated -> begin,rollback,release
```

On success the log is begin, commit, release; on failure begin, rollback, release, and the original exception still reaches the caller. `finally` guarantees the release in both cases.

#### Example: Scenario solution: import with collected errors

```php
<?php
declare(strict_types=1);

final class ImportFailed extends RuntimeException
{
    /** @param array<int,string> $rowErrors */
    public function __construct(public readonly array $rowErrors, public readonly int $imported)
    {
        parent::__construct(sprintf('%d row(s) failed, %d imported', count($rowErrors), $imported));
    }
}

function import_row(array $row): array
{
    if (($row['sku'] ?? '') === '') { throw new InvalidArgumentException('missing SKU'); }
    if (!is_numeric($row['qty'] ?? null) || (int) $row['qty'] < 0) { throw new InvalidArgumentException('bad quantity'); }
    return ['sku' => $row['sku'], 'qty' => (int) $row['qty']];
}

function import_all(array $rows): array
{
    $done = [];
    $errors = [];
    foreach ($rows as $i => $row) {
        try {
            $done[] = import_row($row);
        } catch (InvalidArgumentException $e) {
            $errors[$i + 1] = $e->getMessage();
        }
    }
    if ($errors !== []) {
        throw new ImportFailed($errors, count($done));
    }
    return $done;
}

$rows = [['sku' => 'A1', 'qty' => '5'], ['sku' => '', 'qty' => '1'], ['sku' => 'B2', 'qty' => 'x'], ['sku' => 'C3', 'qty' => '0']];
try {
    import_all($rows);
} catch (ImportFailed $e) {
    echo $e->getMessage(), "\n";
    foreach ($e->rowErrors as $row => $why) { echo "  row $row: $why\n"; }
}
echo count(import_all([['sku' => 'Z9', 'qty' => '2']])), " row imported cleanly\n";
```

Expected output:

```text
2 row(s) failed, 2 imported
  row 2: missing SKU
  row 3: bad quantity
1 row imported cleanly
```

Bad rows do not stop the import; their messages are collected and reported together in one exception that also says how many rows succeeded.
