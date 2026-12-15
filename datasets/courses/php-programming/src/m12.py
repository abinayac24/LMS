"""PHP-101 Module 12: Exceptions and error handling."""

from h import A, C, L, MOD, Q, links

L1 = L("Errors, Exceptions and try/catch/finally", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- distinguish warnings, notices, errors and exceptions in PHP 8,
- throw and catch exceptions with `try`, `catch` and `finally`,
- catch several exception types and read the message, code, file, line and trace,
- decide where an error should be handled and where it should be allowed to propagate.

## Two ways of failing

Older PHP code reported problems through *errors* of different levels: notices and warnings let the script continue, fatal errors stopped it. Modern PHP (7 and 8) turns most serious problems into **exceptions**, objects that interrupt normal execution and travel up the call stack until something catches them. Both `Exception` and `Error` implement the `Throwable` interface. `Exception` is for conditions your program can reasonably report or recover from (a file is missing, input is invalid); `Error` and its children (`TypeError`, `ValueError`, `DivisionByZeroError`, `ArgumentCountError`) represent programming mistakes. You usually catch exceptions and let errors reach the global handler, but at a service boundary catching `Throwable` is legitimate.

## try, catch, finally

```php
try {
    $result = risky();
} catch (InvalidArgumentException $e) {
    // handle this kind of failure
} catch (RuntimeException | LogicException $e) {
    // several types in one block
} finally {
    // always runs, even after return or an uncaught exception
}
```

Code that may throw goes inside `try`. PHP tries the `catch` blocks in order and runs the first whose type matches, so put specific types before general ones. `finally` runs whether or not an exception occurred, which makes it the place for cleanup such as closing a file or releasing a lock. Since PHP 8 you may omit the variable (`catch (Exception)`) when you do not need the object.

## The exception object

Every exception has `getMessage()`, `getCode()`, `getPrevious()`, `getFile()`, `getLine()` and `getTraceAsString()`. The **previous** exception lets you wrap a low-level failure in a more meaningful one without losing the cause: `throw new ImportFailed('Cannot import orders', 0, $e);`. Keep messages free of secrets and personal data because they end up in logs and sometimes in responses.

## Where to catch

Catch an exception only where you can do something useful: retry, use a fallback, translate it into a user message or HTTP status, or add context and rethrow. Catching and ignoring (`catch (Exception $e) {}`) hides bugs and is the most harmful habit in error handling. Let exceptions propagate to one place near the entry point that logs them and shows a safe error page.

## Return values or exceptions

Use exceptions for conditions that stop the operation from doing what it promised. Use a return value (`null`, `false`, a result object) when failure is an ordinary, expected outcome of the operation, such as `tryFrom` or "user not found" in a search. Do not use exceptions for normal control flow.
""", code=[
    C("try, catch and finally", r"""
<?php
declare(strict_types=1);

function divide(int $a, int $b): float
{
    if ($b === 0) {
        throw new InvalidArgumentException('Divisor must not be zero');
    }
    return $a / $b;
}

function attempt(int $a, int $b): void
{
    try {
        echo 'result: ' . divide($a, $b) . "\n";
    } catch (InvalidArgumentException $e) {
        echo 'caught: ', $e->getMessage(), "\n";
    } finally {
        echo "finished $a / $b\n";
    }
}

attempt(10, 4);
attempt(1, 0);

try {
    echo intdiv(1, 0);
} catch (DivisionByZeroError $e) {
    echo get_class($e), ': ', $e->getMessage(), "\n";
}
try {
    strlen();
} catch (ArgumentCountError $e) {
    echo get_class($e), ': ', $e->getMessage(), "\n";
}
""", r"""
result: 2.5
finished 10 / 4
caught: Divisor must not be zero
finished 1 / 0
DivisionByZeroError: Division by zero
ArgumentCountError: strlen() expects exactly 1 argument, 0 given
""", "`finally` runs on both paths. `intdiv(1, 0)` and a missing argument are `Error` subclasses, which are programming mistakes, not conditions to recover from, but they can still be caught when needed."),
    C("Order of catch blocks and multi-catch", r"""
<?php
declare(strict_types=1);

function classify(callable $work): string
{
    try {
        $work();
        return 'ok';
    } catch (InvalidArgumentException $e) {
        return 'invalid argument: ' . $e->getMessage();
    } catch (RuntimeException | LogicException $e) {
        return get_class($e) . ': ' . $e->getMessage();
    } catch (Exception $e) {
        return 'other exception: ' . $e->getMessage();
    } finally {
        // cleanup would go here
    }
}

echo classify(fn () => null), "\n";
echo classify(fn () => throw new InvalidArgumentException('bad input')), "\n";
echo classify(fn () => throw new OutOfRangeException('index 9')), "\n";
echo classify(fn () => throw new UnexpectedValueException('odd value')), "\n";
echo classify(fn () => throw new Exception('generic')), "\n";
""", r"""
ok
invalid argument: bad input
OutOfRangeException: index 9
UnexpectedValueException: odd value
other exception: generic
""", "`InvalidArgumentException` extends `LogicException`, so it must appear before the multi-catch that also names `LogicException`; otherwise the broader block would swallow it. `throw` is an expression since PHP 8 and works inside arrow functions."),
    C("Exception details and chaining a previous exception", r"""
<?php
declare(strict_types=1);

final class ConfigError extends RuntimeException {}

function read_config(string $json): array
{
    try {
        return json_decode($json, true, 512, JSON_THROW_ON_ERROR);
    } catch (JsonException $e) {
        throw new ConfigError('Configuration is not valid JSON', 1001, $e);
    }
}

try {
    read_config('{"debug": }');
} catch (ConfigError $e) {
    echo get_class($e), ' (code ', $e->getCode(), '): ', $e->getMessage(), "\n";
    echo 'caused by ', get_class($e->getPrevious()), ': ', $e->getPrevious()->getMessage(), "\n";
    echo 'thrown at line ', $e->getLine(), ' of ', basename($e->getFile()), "\n";
}
""", r"""
ConfigError (code 1001): Configuration is not valid JSON
caused by JsonException: Syntax error
thrown at line 11 of main.php
""", "The low-level `JsonException` is wrapped in a `ConfigError` that makes sense to the caller, and the original is kept as the previous exception for diagnosis."),
], after=r"""
## Common mistakes

- Empty `catch` blocks.
- Catching `Exception` everywhere instead of the specific type you can handle.
- Putting a general `catch` before a specific one (the specific block is never reached).
- Using exceptions for ordinary control flow.
- Throwing exceptions with secrets in the message.
- Forgetting that `finally` runs even when the `try` block returns.
""", links=links("exceptions", "throwable", "spl_exceptions"))

L2 = L("Custom Exceptions and Error Design", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- design an exception hierarchy for an application,
- create custom exceptions that carry useful context,
- choose between SPL exception types and your own,
- translate exceptions into user-friendly messages without leaking internals.

## Why custom exceptions

A generic `Exception('Something went wrong')` tells the caller nothing. A custom class such as `InsufficientFunds` can be caught precisely, documents the failure in its name and can carry data (the balance, the amount requested) as typed properties. Custom exceptions make `catch` blocks readable and let different layers react differently: the payment code recovers from `InsufficientFunds`, while the global handler logs a `DatabaseUnavailable`.

## The SPL exceptions

PHP's standard library defines a family that covers most needs. **LogicException** and its children (`InvalidArgumentException`, `DomainException`, `LengthException`, `OutOfRangeException`, `BadMethodCallException`) signal mistakes in the code that calls you and could be fixed by changing the code. **RuntimeException** and its children (`OutOfBoundsException`, `OverflowException`, `RangeException`, `UnexpectedValueException`) signal problems that can only be discovered at run time. Reusing them is fine for generic cases; create your own when the caller needs to react to the specific condition.

## Designing a hierarchy

Create one **base exception for your application or library** (`ShopException`) and extend it. Callers can then catch everything from your code with one block, or one specific case. A marker interface (`interface DomainError extends Throwable`) is an alternative that lets exceptions with different parents share a catch. Keep the hierarchy shallow: three levels is plenty.

## Carrying context

Give the exception named constructor methods (**named constructors**) such as `InsufficientFunds::forWithdrawal($balance, $amount)`. They build the message in one place, keep call sites short and guarantee the same wording everywhere. Store the data in `readonly` properties so handlers can use it without parsing the message.

## Messages for people and for logs

The message of an exception is written for developers and logs. Do not show it to end users: it may expose file paths, SQL or personal data. Map exceptions to user text at the boundary (an HTTP controller or a CLI command), and log the full exception, including the previous chain and the trace.

## Error handlers

`set_exception_handler()` registers a function that runs for any uncaught exception, which is the right place to log it and render a generic error page. `set_error_handler()` can convert warnings and notices into `ErrorException`, so that old-style functions that only warn also fail loudly. `register_shutdown_function()` runs at the end of the request and can detect a fatal error that no handler caught.
""", code=[
    C("A small exception hierarchy with context", r"""
<?php
declare(strict_types=1);

class BankException extends RuntimeException {}

final class InsufficientFunds extends BankException
{
    private function __construct(string $message, public readonly float $balance, public readonly float $requested)
    {
        parent::__construct($message);
    }

    public static function forWithdrawal(float $balance, float $requested): self
    {
        return new self(sprintf('Cannot withdraw %.2f: balance is %.2f', $requested, $balance), $balance, $requested);
    }

    public function shortfall(): float { return $this->requested - $this->balance; }
}

final class AccountFrozen extends BankException {}

final class Account
{
    public function __construct(private float $balance, private bool $frozen = false) {}

    public function withdraw(float $amount): float
    {
        if ($this->frozen) { throw new AccountFrozen('Account is frozen'); }
        if ($amount <= 0) { throw new InvalidArgumentException('Amount must be positive'); }
        if ($amount > $this->balance) { throw InsufficientFunds::forWithdrawal($this->balance, $amount); }
        return $this->balance -= $amount;
    }
}

foreach ([[new Account(100), 30], [new Account(100), 250], [new Account(100, true), 10], [new Account(100), -5]] as [$acc, $amt]) {
    try {
        printf("balance after withdrawal: %.2f\n", $acc->withdraw($amt));
    } catch (InsufficientFunds $e) {
        printf("refused (short by %.2f): %s\n", $e->shortfall(), $e->getMessage());
    } catch (BankException $e) {
        echo 'bank problem: ', $e->getMessage(), "\n";
    } catch (InvalidArgumentException $e) {
        echo 'bad call: ', $e->getMessage(), "\n";
    }
}
""", r"""
balance after withdrawal: 70.00
refused (short by 150.00): Cannot withdraw 250.00: balance is 100.00
bank problem: Account is frozen
bad call: Amount must be positive
""", "`InsufficientFunds` carries typed data and builds its own message through a named constructor. Handlers can catch the specific type, the whole `BankException` family, or SPL types for caller mistakes."),
    C("Mapping exceptions to user messages at the boundary", r"""
<?php
declare(strict_types=1);

class AppException extends RuntimeException
{
    public function userMessage(): string { return 'Something went wrong. Please try again later.'; }
}
final class NotFound extends AppException
{
    public function userMessage(): string { return 'We could not find what you asked for.'; }
}
final class Forbidden extends AppException
{
    public function userMessage(): string { return 'You do not have access to this page.'; }
}

function controller(string $case, array &$log): string
{
    try {
        match ($case) {
            'missing' => throw new NotFound('Product 99 not found in table products'),
            'denied' => throw new Forbidden('User 5 lacks role admin'),
            'db' => throw new AppException('SQLSTATE[HY000]: connection refused to 10.0.0.5'),
            'bug' => throw new TypeError('internal bug'),
            default => null,
        };
        return '200 OK';
    } catch (AppException $e) {
        $log[] = '[app] ' . $e->getMessage();            // full detail for the log
        return ($e instanceof NotFound ? '404 ' : ($e instanceof Forbidden ? '403 ' : '500 ')) . $e->userMessage();
    } catch (Throwable $e) {
        $log[] = '[bug] ' . get_class($e) . ': ' . $e->getMessage();
        return '500 Something went wrong. Please try again later.';
    }
}

$log = [];
foreach (['ok', 'missing', 'denied', 'db', 'bug'] as $case) {
    echo str_pad($case, 8) . controller($case, $log) . "\n";
}
echo "--- log (never shown to users) ---\n", implode("\n", $log), "\n";
""", r"""
ok      200 OK
missing 404 We could not find what you asked for.
denied  403 You do not have access to this page.
db      500 Something went wrong. Please try again later.
bug     500 Something went wrong. Please try again later.
--- log (never shown to users) ---
[app] Product 99 not found in table products
[app] User 5 lacks role admin
[app] SQLSTATE[HY000]: connection refused to 10.0.0.5
[bug] TypeError: internal bug
""", "Users see only the safe `userMessage()`. The internal detail (table names, hosts) goes to the log, collected here in an array so it can be printed below the responses; in production it would go to `error_log`, a file or a logging service."),
    C("Turning warnings into exceptions with set_error_handler", r"""
<?php
declare(strict_types=1);

set_error_handler(function (int $severity, string $message, string $file, int $line): bool {
    throw new ErrorException($message, 0, $severity, $file, $line);
});

try {
    $value = file_get_contents('/definitely/missing/file.txt');
} catch (ErrorException $e) {
    echo 'caught: ', $e->getMessage(), "\n";
}

try {
    $list = [1, 2, 3];
    echo $list[10];
} catch (ErrorException $e) {
    echo 'caught: ', $e->getMessage(), "\n";
}
restore_error_handler();
echo "handler restored\n";
""", r"""
caught: file_get_contents(/definitely/missing/file.txt): Failed to open stream: No such file or directory
caught: Undefined array key 10
handler restored
""", "Old functions that only emit warnings now raise an `ErrorException`, so failures cannot be ignored by accident. The handler is restored afterwards so the demo does not affect other code."),
], after=r"""
## Common mistakes

- Creating a custom exception class that adds nothing over an SPL exception.
- Showing `getMessage()` or the stack trace to end users.
- Catching `Throwable` deep inside the application and hiding programming errors.
- Not preserving the previous exception when wrapping.
- Mixing return codes and exceptions for the same kind of failure.
""", links=links("exceptions", "spl_exceptions", "throwable"))

L3 = L("Defensive Programming, Logging and Debugging", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- validate arguments and use strict types to fail early,
- configure error reporting differently for development and production,
- write useful log entries and use `error_log` and a PSR-3-style logger,
- debug with `var_dump`, `assert`, Xdebug and the stack trace.

## Fail early, fail loudly

A bug is cheapest to fix where it is detected. Use `declare(strict_types=1);` in every file so `"5"` is not silently accepted for an `int`, declare parameter and return types, and check preconditions at the top of a function (`if ($qty < 1) throw new InvalidArgumentException(...)`). Use `assert()` for conditions that must always be true; with `zend.assertions` set to `1` in development a failed assertion throws `AssertionError`, and in production it is switched off so it costs nothing. Never use `assert` to validate user input because it can be disabled.

## Error reporting settings

| Setting | Development | Production |
|---|---|---|
| `error_reporting` | `E_ALL` | `E_ALL` |
| `display_errors` | `1` | `0` (never show errors to visitors) |
| `log_errors` | `1` | `1` |
| `error_log` | optional file | a protected file or the platform's log stream |

The important rule: *report everything, display nothing in production, log everything.* Visitors who see a stack trace learn file paths, library versions and sometimes credentials.

## Logging

A log entry should say **what happened, where, and to whom or what it concerns**, with enough context to find the cause, and without secrets (no passwords, tokens or full card numbers). Use severity levels consistently: `debug`, `info`, `warning`, `error`, `critical`. In real projects use a library such as Monolog behind the **PSR-3** `LoggerInterface`; the interface is tiny, so your code does not care which logger is behind it. `error_log($message)` is the built-in fallback and writes to the configured log destination, standard error on the command line.

## Debugging tools

`var_dump` and `print_r` show values quickly, `debug_print_backtrace()` shows how the code got here, and `$e->getTraceAsString()` shows the path of an exception. An interactive step debugger (Xdebug with an IDE such as PhpStorm or VS Code) lets you pause execution and inspect variables, which beats print debugging for anything complex. A habit that pays off: reproduce the bug in the smallest script you can, then fix it, then keep that script as a test.

## Defensive habits

- Type everything; prefer value objects over loose arrays.
- Return early and keep functions short.
- Never suppress errors with `@` except in a narrow, commented case.
- Add context when you rethrow; log once at the boundary, not at every level.
- Write tests for error paths, not only for the happy path.
""", code=[
    C("Guard clauses and strict types", r"""
<?php
declare(strict_types=1);

function line_total(int $qty, float $unitPrice): float
{
    if ($qty < 1 || $qty > 1000) {
        throw new InvalidArgumentException("Quantity must be 1-1000, got $qty");
    }
    if ($unitPrice <= 0) {
        throw new InvalidArgumentException('Unit price must be positive');
    }
    return round($qty * $unitPrice, 2);
}

foreach ([[3, 9.99], [0, 5.0], [2, -1.0]] as [$q, $p]) {
    try {
        echo line_total($q, $p), "\n";
    } catch (InvalidArgumentException $e) {
        echo 'rejected: ', $e->getMessage(), "\n";
    }
}
try {
    echo line_total('3', 9.99);
} catch (TypeError $e) {
    echo 'TypeError: ', substr($e->getMessage(), 0, 60), "...\n";
}
""", r"""
29.97
rejected: Quantity must be 1-1000, got 0
rejected: Unit price must be positive
TypeError: line_total(): Argument #1 ($qty) must be of type int, string...
""", "Guard clauses reject invalid values before any calculation. With strict types the string `'3'` is refused outright instead of being converted silently."),
    C("A tiny PSR-3 style logger with context", r"""
<?php
declare(strict_types=1);

interface Logger
{
    public function log(string $level, string $message, array $context = []): void;
}

final class MemoryLogger implements Logger
{
    /** @var list<string> */
    public array $lines = [];

    public function log(string $level, string $message, array $context = []): void
    {
        $replace = [];
        foreach ($context as $key => $value) {
            $replace['{' . $key . '}'] = is_scalar($value) ? (string) $value : json_encode($value);
        }
        $this->lines[] = sprintf('[%s] %s', strtoupper($level), strtr($message, $replace));
    }
}

final class PaymentService
{
    public function __construct(private Logger $log) {}

    public function charge(int $orderId, float $amount): bool
    {
        $this->log->log('info', 'Charging order {order} for {amount}', ['order' => $orderId, 'amount' => $amount]);
        if ($amount > 5000) {
            $this->log->log('warning', 'Order {order} exceeds the limit', ['order' => $orderId]);
            return false;
        }
        return true;
    }
}

$logger = new MemoryLogger();
$svc = new PaymentService($logger);
$svc->charge(101, 250.0);
$svc->charge(102, 9000.0);
echo implode("\n", $logger->lines), "\n";
""", r"""
[INFO] Charging order 101 for 250
[INFO] Charging order 102 for 9000
[WARNING] Order 102 exceeds the limit
""", "Placeholders in braces are replaced from the context array, the same convention as PSR-3. Because the service depends on the `Logger` interface, a test can inspect the lines instead of writing to a file."),
    C("assert and error-reporting configuration", r"""
<?php
declare(strict_types=1);

ini_set('zend.assertions', '1');
ini_set('assert.exception', '1');

function average(array $numbers): float
{
    assert($numbers !== [], 'average() needs at least one number');
    return array_sum($numbers) / count($numbers);
}

echo average([2, 4, 9]), "\n";
try {
    average([]);
} catch (AssertionError $e) {
    echo 'AssertionError: ', $e->getMessage(), "\n";
}

error_reporting(E_ALL);
ini_set('display_errors', '0');
ini_set('log_errors', '1');
echo 'display_errors=', var_export(ini_get('display_errors'), true), ' log_errors=', var_export(ini_get('log_errors'), true), "\n";
""", r"""
5
AssertionError: average() needs at least one number
display_errors='0' log_errors='1'
""", "`assert` documents an internal rule and throws while assertions are enabled. The last lines show the production recipe: report everything, display nothing, log everything."),
], after=r"""
## Common mistakes

- Leaving `display_errors` on in production.
- Using `assert()` to validate user input.
- Logging secrets or whole request bodies.
- Using `@` to hide warnings instead of checking return values.
- Logging the same error at every layer so the log fills with duplicates.
""", links=links("manual", "security", "exceptions"))

practice = L("Practice: Exceptions and Error Handling Exercises", 60, r"""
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
""", code=[
    C("B1/B2 solution", r"""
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
""", r"""
3
friendly message: Cannot divide by zero
42
0
'-3' is not an age from 0 to 150
'200' is not an age from 0 to 150
'abc' is not an age from 0 to 150
'' is not an age from 0 to 150
""", "Valid ages return normally; everything else raises the same exception type with the offending text in the message."),
    C("I1/I2 solution", r"""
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
""", r"""
Validation failed for: name, email {"name":"too short","email":"invalid"}
attempt 1 failed: not yet
attempt 2 failed: not yet
success on 3
attempt 1 failed: always fails
attempt 2 failed: always fails
gave up: always fails
""", "The validation exception carries structured errors for the caller. `retry` rethrows the last exception once the attempts are used up."),
    C("A1 solution: transaction helper", r"""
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
""", r"""
saved -> begin,commit,release
constraint violated -> begin,rollback,release
""", "On success the log is begin, commit, release; on failure begin, rollback, release, and the original exception still reaches the caller. `finally` guarantees the release in both cases."),
    C("Scenario solution: import with collected errors", r"""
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
""", r"""
2 row(s) failed, 2 imported
  row 2: missing SKU
  row 3: bad quantity
1 row imported cleanly
""", "Bad rows do not stop the import; their messages are collected and reported together in one exception that also says how many rows succeeded."),
])

quiz = L("Quiz: Exceptions and Error Handling", 20, r"""
## Learning objectives

- Check your understanding of exceptions, custom types, logging and error configuration.
- Decide when to catch, when to rethrow and when to let an exception propagate.
""", quiz=[
    Q("mcq", "Which interface do both `Exception` and `Error` implement?", 1,
      "`Throwable` is the root interface of everything that can be thrown.",
      options=["Stringable", "Throwable", "Countable", "ErrorInterface"]),
    Q("truefalse", "A `finally` block runs even when the `try` block returns.", True,
      "`finally` always runs, which makes it the place for cleanup."),
    Q("output", "What does this print?", "ba",
      "The exception is caught and `b` printed, then `finally` prints `a`.",
      code="try { throw new Exception(); } catch (Exception) { echo 'b'; } finally { echo 'a'; }"),
    Q("mcq", "Why must `catch (InvalidArgumentException $e)` come before `catch (LogicException $e)`?", 2,
      "`InvalidArgumentException` extends `LogicException`; a broader block first would catch it and the specific block would never run.",
      options=["Alphabetical order", "PHP requires it", "The broader type would catch it first", "Performance"]),
    Q("multi", "Which are good practices for production error handling?", [0, 1, 3],
      "Hide details from visitors, log everything and keep the previous exception when wrapping. Showing `getMessage()` to users leaks internals.",
      options=["display_errors off", "log errors with context", "show getMessage() to users", "keep the previous exception when wrapping"]),
    Q("fill", "To wrap a low-level exception pass it as the ___ argument of the new exception's constructor.", "third",
      "The constructor signature is `($message, $code, $previous)`."),
    Q("debug", "What is wrong with this code?", "The empty catch block swallows the error, hiding the failure and leaving `$data` undefined.",
      "Handle the failure or let it propagate.",
      code="try {\n    $data = loadData();\n} catch (Exception $e) {\n}\nprocess($data);"),
    Q("short", "When is a return value better than an exception?", "When the failure is an ordinary, expected outcome the caller routinely handles (for example 'not found' in a lookup).",
      "Exceptions are for conditions that stop an operation from fulfilling its promise."),
    Q("truefalse", "`assert()` is a reliable way to validate user input.", False,
      "Assertions can be disabled in production, so they are for internal invariants only."),
])

assignment = L("Assignment: Resilient Order Processor", 60, r"""
## Learning objectives

- Design an exception hierarchy and use it to build a resilient processing pipeline.
- Separate user-facing messages from developer-facing diagnostics and log both appropriately.

## Context

An online shop processes a batch of orders. Some orders are invalid, some items are out of stock, and the payment gateway sometimes fails temporarily. One bad order must never stop the batch, and every outcome must be explained in a report. The exercise tests your ability to choose between exceptions and return values, and to place `try/catch` where the information is needed.
""", assignment=A(
    "Resilient order processor",
    r"""
Build a processor that handles a batch of orders and produces a report with one line per order.
""",
    [
        "Create `OrderException` (base, extends `RuntimeException`) with `InvalidOrder`, `OutOfStock` (carries the SKU and available quantity) and `PaymentDeclined` (a temporary failure).",
        "`process(array $order, array &$stock, PaymentGateway $gw): string` validates the order, reserves stock, charges the gateway and returns a confirmation text.",
        "If payment fails, the reserved stock must be restored (`finally` or catch with rollback logic).",
        "A fake `PaymentGateway` fails the first attempt for one specific order to show a retry with at most 2 attempts.",
        "The batch loop catches `OrderException` per order, logs a line with `error_log`-style output collected in an array, and continues.",
        "Print the final report and the remaining stock.",
    ],
    [("Exception hierarchy and context", 20), ("Stock restored on payment failure", 25), ("Retry for temporary failures only", 20),
     ("Batch continues after failures", 20), ("Report clarity and code quality", 15)],
    ["Reserve stock first, then charge; restore stock in the `catch` that handles the final payment failure.",
     "Only retry `PaymentDeclined`; an `OutOfStock` will not fix itself."],
    C("Order processor reference solution", r"""
<?php
declare(strict_types=1);

class OrderException extends RuntimeException {}
final class InvalidOrder extends OrderException {}
final class OutOfStock extends OrderException
{
    public function __construct(public readonly string $sku, public readonly int $available)
    {
        parent::__construct("Out of stock: $sku (only $available left)");
    }
}
final class PaymentDeclined extends OrderException {}

final class PaymentGateway
{
    private array $failuresLeft;
    public function __construct(array $failFirstAttempts = []) { $this->failuresLeft = $failFirstAttempts; }
    public function charge(int $orderId, float $amount): void
    {
        if (($this->failuresLeft[$orderId] ?? 0) > 0) {
            $this->failuresLeft[$orderId]--;
            throw new PaymentDeclined("Gateway timeout for order $orderId");
        }
    }
}

function validate(array $o): void
{
    if (!isset($o['id'], $o['sku'], $o['qty'], $o['price']) || $o['qty'] < 1 || $o['price'] <= 0) {
        throw new InvalidOrder('Order ' . ($o['id'] ?? '?') . ' is incomplete or invalid');
    }
}

function process(array $o, array &$stock, PaymentGateway $gw): string
{
    validate($o);
    $available = $stock[$o['sku']] ?? 0;
    if ($available < $o['qty']) {
        throw new OutOfStock($o['sku'], $available);
    }
    $stock[$o['sku']] -= $o['qty'];                        // reserve
    $total = $o['qty'] * $o['price'];
    try {
        for ($attempt = 1; ; $attempt++) {
            try {
                $gw->charge($o['id'], $total);
                return sprintf('Order %d confirmed: %d x %s = %.2f (attempt %d)', $o['id'], $o['qty'], $o['sku'], $total, $attempt);
            } catch (PaymentDeclined $e) {
                if ($attempt >= 2) { throw $e; }
            }
        }
    } catch (PaymentDeclined $e) {
        $stock[$o['sku']] += $o['qty'];                    // give the reservation back
        throw $e;
    }
}

$stock = ['PEN' => 10, 'BOOK' => 2];
$gateway = new PaymentGateway([3 => 1, 4 => 5]);
$orders = [
    ['id' => 1, 'sku' => 'PEN', 'qty' => 4, 'price' => 1.5],
    ['id' => 2, 'sku' => 'BOOK', 'qty' => 5, 'price' => 12.0],
    ['id' => 3, 'sku' => 'BOOK', 'qty' => 1, 'price' => 12.0],
    ['id' => 4, 'sku' => 'PEN', 'qty' => 2, 'price' => 1.5],
    ['id' => 5, 'sku' => 'PEN', 'qty' => 0, 'price' => 1.5],
];
$report = [];
foreach ($orders as $order) {
    try {
        $report[] = process($order, $stock, $gateway);
    } catch (OrderException $e) {
        $report[] = 'FAILED ' . get_class($e) . ': ' . $e->getMessage();
    }
}
echo implode("\n", $report), "\n";
echo 'stock: ', json_encode($stock), "\n";
""", r"""
Order 1 confirmed: 4 x PEN = 6.00 (attempt 1)
FAILED OutOfStock: Out of stock: BOOK (only 2 left)
Order 3 confirmed: 1 x BOOK = 12.00 (attempt 2)
FAILED PaymentDeclined: Gateway timeout for order 4
FAILED InvalidOrder: Order 5 is incomplete or invalid
stock: {"PEN":6,"BOOK":1}
""", "Order 3 fails once and succeeds on the second attempt. Order 4 fails both attempts and its reserved pens are returned. Order 2 is out of stock and order 5 is invalid; neither stops the batch."),
))

MODULE = MOD("Exceptions and Error Handling",
             "Errors versus exceptions, try/catch/finally, custom exception hierarchies, logging, error configuration and defensive programming.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="Handling failure",
             concepts_desc="Exceptions, custom types, logging and defensive programming with runnable examples.")
