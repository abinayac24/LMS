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

#### Example: Guard clauses and strict types

```php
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
```

Expected output:

```text
29.97
rejected: Quantity must be 1-1000, got 0
rejected: Unit price must be positive
TypeError: line_total(): Argument #1 ($qty) must be of type int, string...
```

Guard clauses reject invalid values before any calculation. With strict types the string `'3'` is refused outright instead of being converted silently.

#### Example: A tiny PSR-3 style logger with context

```php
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
```

Expected output:

```text
[INFO] Charging order 101 for 250
[INFO] Charging order 102 for 9000
[WARNING] Order 102 exceeds the limit
```

Placeholders in braces are replaced from the context array, the same convention as PSR-3. Because the service depends on the `Logger` interface, a test can inspect the lines instead of writing to a file.

#### Example: assert and error-reporting configuration

```php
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
```

Expected output:

```text
5
AssertionError: average() needs at least one number
display_errors='0' log_errors='1'
```

`assert` documents an internal rule and throws while assertions are enabled. The last lines show the production recipe: report everything, display nothing, log everything.

## Common mistakes

- Leaving `display_errors` on in production.
- Using `assert()` to validate user input.
- Logging secrets or whole request bodies.
- Using `@` to hide warnings instead of checking return values.
- Logging the same error at every layer so the log fills with duplicates.
