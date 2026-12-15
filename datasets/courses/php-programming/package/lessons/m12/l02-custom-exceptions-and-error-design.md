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

#### Example: A small exception hierarchy with context

```php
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
```

Expected output:

```text
balance after withdrawal: 70.00
refused (short by 150.00): Cannot withdraw 250.00: balance is 100.00
bank problem: Account is frozen
bad call: Amount must be positive
```

`InsufficientFunds` carries typed data and builds its own message through a named constructor. Handlers can catch the specific type, the whole `BankException` family, or SPL types for caller mistakes.

#### Example: Mapping exceptions to user messages at the boundary

```php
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
```

Expected output:

```text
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
```

Users see only the safe `userMessage()`. The internal detail (table names, hosts) goes to the log, collected here in an array so it can be printed below the responses; in production it would go to `error_log`, a file or a logging service.

#### Example: Turning warnings into exceptions with set_error_handler

```php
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
```

Expected output:

```text
caught: file_get_contents(/definitely/missing/file.txt): Failed to open stream: No such file or directory
caught: Undefined array key 10
handler restored
```

Old functions that only emit warnings now raise an `ErrorException`, so failures cannot be ignored by accident. The handler is restored afterwards so the demo does not affect other code.

## Common mistakes

- Creating a custom exception class that adds nothing over an SPL exception.
- Showing `getMessage()` or the stack trace to end users.
- Catching `Throwable` deep inside the application and hiding programming errors.
- Not preserving the previous exception when wrapping.
- Mixing return codes and exceptions for the same kind of failure.
