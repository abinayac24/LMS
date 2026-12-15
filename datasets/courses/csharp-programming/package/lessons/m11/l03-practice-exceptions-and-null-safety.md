## Learning objectives

By the end of this practice lesson you will be able to:

- build custom exception classes preserving `InnerException` chains,
- protect methods with .NET 8 `Argument...ThrowIf...` helpers and nullable flow analysis,
- diagnose `throw ex;` stack-trace loss and unguarded `string?` dereferences.

## Exercise 1 (beginner): Throw helpers & `TryParse`

Write `CreateOrder(string sku, int qty)` using `ArgumentException.ThrowIfNullOrWhiteSpace(sku)` and `ArgumentOutOfRangeException.ThrowIfNegativeOrZero(qty)`.

## Exercise 2 (intermediate): Wrapping inner exceptions

Write `LoadSetting(string json)` wrapping `JsonException` inside a custom `SettingsException("Bad config", ex)` while keeping `ex` in `.InnerException`.

## Exercise 3 (intermediate): Safe nullable dictionary lookup

Look up optional user preferences in nested dictionaries using `?.` and `??` without triggering nullability warnings or `NullReferenceException`.

## Exercise 4 (debugging): `throw ex;` erasing the stack trace

```csharp
catch (IOException ex)
{
    Log(ex);
    throw ex; // BUG: destroys original stack trace!
}
```

Replace `throw ex;` with `throw;` so the original failing frame inside the I/O call stays intact in diagnostics.

## Exercise 5 (advanced): Real-world scenario, transactional rollback in `try/catch/finally`

Simulate a resource lock + step-2 failure that rolls back step-1 state in `catch`, releases the lock in `finally`, and rethrows cleanly with `throw;`. Verifying `lockOpen == False` after an exception confirms why deterministic `finally` cleanup guarantees prevent deadlocks or stuck file locks even under partial transaction faults.

## Walkthrough and engineering takeaways

- In Exercise 1, `.NET 8` static throw helpers capture the failing `ParamName` automatically via `[CallerArgumentExpression]`, eliminating copy-paste string bugs like `nameof(oldParam)`.
- In Exercise 2, wrapping low-level `JsonException` inside `SettingsException` keeps caller `catch` blocks focused on domain errors while `ex.InnerException` still exposes the underlying JSON failure details.
- In Exercise 4, `throw;` vs `throw ex;` makes the difference between diagnosing faults in seconds vs guessing blindly from truncated crash logs.

#### Example: Solutions 1, 2 & 5: throw helpers, InnerException wrapping and finally rollback

```csharp
using System.Text.Json;

try { CreateOrder(" ", 2); }
catch (ArgumentException ex) { Console.WriteLine($"Ex1 blank sku: {ex.GetType().Name}"); }

try { CreateOrder("KB-1", 0); }
catch (ArgumentOutOfRangeException ex) { Console.WriteLine($"Ex1 bad qty: {ex.ParamName}"); }

try { LoadPort("{bad"); }
catch (SettingsException ex) { Console.WriteLine($"Ex2: {ex.Message} -> inner={ex.InnerException?.GetType().Name}"); }

var state = new Ledger(100);
try
{
    state.TransferWithFault(40);
}
catch (InvalidOperationException ex)
{
    Console.WriteLine($"Ex5 caught: {ex.Message}, balance={state.Balance}, lockOpen={state.LockOpen}");
}

static void CreateOrder(string sku, int qty)
{
    ArgumentException.ThrowIfNullOrWhiteSpace(sku);
    ArgumentOutOfRangeException.ThrowIfNegativeOrZero(qty);
}

static int LoadPort(string json)
{
    try
    {
        using var doc = JsonDocument.Parse(json);
        return doc.RootElement.GetProperty("port").GetInt32();
    }
    catch (JsonException ex)
    {
        throw new SettingsException("Failed to parse settings JSON", ex);
    }
}

public sealed class SettingsException(string msg, Exception inner) : Exception(msg, inner);

public sealed class Ledger(int initial)
{
    public int Balance { get; private set; } = initial;
    public bool LockOpen { get; private set; }
    public void TransferWithFault(int amt)
    {
        LockOpen = true;
        int snapshot = Balance;
        try
        {
            Balance -= amt;
            throw new InvalidOperationException("remote ledger timeout");
        }
        catch
        {
            Balance = snapshot;
            throw;
        }
        finally
        {
            LockOpen = false;
        }
    }
}
```

Expected output:

```text
Ex1 blank sku: ArgumentException
Ex1 bad qty: qty
Ex2: Failed to parse settings JSON -> inner=JsonReaderException
Ex5 caught: remote ledger timeout, balance=100, lockOpen=False
```

- `catch { Balance = snapshot; throw; }` rolls back `Balance` to `100`, `finally` clears `LockOpen = false`, and `throw;` preserves the original stack trace.
