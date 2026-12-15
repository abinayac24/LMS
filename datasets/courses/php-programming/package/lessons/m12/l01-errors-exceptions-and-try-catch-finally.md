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

#### Example: try, catch and finally

```php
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
```

Expected output:

```text
result: 2.5
finished 10 / 4
caught: Divisor must not be zero
finished 1 / 0
DivisionByZeroError: Division by zero
ArgumentCountError: strlen() expects exactly 1 argument, 0 given
```

`finally` runs on both paths. `intdiv(1, 0)` and a missing argument are `Error` subclasses, which are programming mistakes, not conditions to recover from, but they can still be caught when needed.

#### Example: Order of catch blocks and multi-catch

```php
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
```

Expected output:

```text
ok
invalid argument: bad input
OutOfRangeException: index 9
UnexpectedValueException: odd value
other exception: generic
```

`InvalidArgumentException` extends `LogicException`, so it must appear before the multi-catch that also names `LogicException`; otherwise the broader block would swallow it. `throw` is an expression since PHP 8 and works inside arrow functions.

#### Example: Exception details and chaining a previous exception

```php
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
```

Expected output:

```text
ConfigError (code 1001): Configuration is not valid JSON
caused by JsonException: Syntax error
thrown at line 11 of main.php
```

The low-level `JsonException` is wrapped in a `ConfigError` that makes sense to the caller, and the original is kept as the previous exception for diagnosis.

## Common mistakes

- Empty `catch` blocks.
- Catching `Exception` everywhere instead of the specific type you can handle.
- Putting a general `catch` before a specific one (the specific block is never reached).
- Using exceptions for ordinary control flow.
- Throwing exceptions with secrets in the message.
- Forgetting that `finally` runs even when the `try` block returns.
