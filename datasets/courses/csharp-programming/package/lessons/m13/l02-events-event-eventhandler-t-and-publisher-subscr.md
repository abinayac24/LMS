## Learning objectives

By the end of this lesson you will be able to:

- declare and raise standard .NET events using `event EventHandler<TEventArgs>`,
- explain why the `event` keyword protects publishers against external `=` overwrites or direct invocation,
- raise events safely with `OnEventName(...)` (`?.Invoke(this, args)`) and unsubscribe handlers (`-=`) to prevent memory leaks.

## Why `event` differs from a plain public delegate field

If you expose `public Action<string>? Changed;`, ANY external caller can overwrite all other subscribers (`pub.Changed = myHandler;`) or invoke `pub.Changed("fake")` directly! Adding the **`event`** keyword restricts external code strictly to **`+=` (subscribe)** and **`-=` (unsubscribe)**, while only the owning class can raise the event!

## Standard .NET event pattern

1. Define an immutable payload inheriting `EventArgs` (or a `record` wrapping `EventArgs`): `public sealed class StockChangedEventArgs(string sku, int newQty) : EventArgs`.
2. Declare `public event EventHandler<StockChangedEventArgs>? StockLow;`.
3. Raise via a `protected virtual void OnStockLow(...)` calling `StockLow?.Invoke(this, args);` (the `?.` null-conditional operator safely handles zero subscribers without a race condition!).

## Real-world application and common mistakes

UI frameworks (WPF, MAUI, Blazor), domain event buses, cache invalidators, and progress reporters use `event EventHandler<T>` everywhere because subscribers attach cleanly without coupling core workflows to downstream listeners. Notice how storing the handler in `EventHandler<StockAlertArgs> logAlert = ...` makes unsubscribing (`-= logAlert`) exact, whereas inline anonymous lambdas cannot be removed individually later!

Common mistakes to watch out for:
- Exposing a raw `public Action<T>? Changed;` delegate field instead of `event`, allowing external callers to erase subscribers with `=` or fake triggers directly.
- **Memory leak warning:** a publisher holds a strong reference to every subscribed listener object — if a short-lived listener subscribes to a long-lived singleton publisher (`+=`), always unsubscribe (`-=`) in `Dispose()` so the listener can be garbage-collected!
- Calling `if (StockLow != null) StockLow(...)` instead of `StockLow?.Invoke(...)`, risking a null-reference race if the last subscriber detaches concurrently.

#### Example: Standard EventHandler<T> publisher-subscriber with safe ?.Invoke

```csharp
var monitor = new InventoryMonitor(threshold: 5);
EventHandler<StockAlertArgs> logAlert = (_, e)
    => Console.WriteLine($"[ALERT] {e.Sku} low: {e.Remaining} left");

monitor.StockLow += logAlert;
monitor.StockLow += (_, e) => Console.WriteLine($"[EMAIL] Reorder {e.Sku}!");

monitor.Deduct("USB-1", 3); // 10 -> 7 (no alert)
monitor.Deduct("USB-1", 4); // 7 -> 3 (triggers both handlers!)

monitor.StockLow -= logAlert; // unsubscribe first handler
monitor.Deduct("USB-1", 1); // 3 -> 2 (only email handler runs)

public sealed class StockAlertArgs(string sku, int remaining) : EventArgs
{
    public string Sku { get; } = sku;
    public int Remaining { get; } = remaining;
}

public sealed class InventoryMonitor(int threshold)
{
    private int _qty = 10;
    public event EventHandler<StockAlertArgs>? StockLow;

    public void Deduct(string sku, int amount)
    {
        _qty -= amount;
        if (_qty <= threshold)
        {
            StockLow?.Invoke(this, new StockAlertArgs(sku, _qty));
        }
    }
}
```

Expected output:

```text
[ALERT] USB-1 low: 3 left
[EMAIL] Reorder USB-1!
[EMAIL] Reorder USB-1!
```

- Storing `logAlert` in a variable lets us cleanly detach it later with `monitor.StockLow -= logAlert;`.
- Notice `StockLow?.Invoke(...)` copies the delegate reference atomically before checking `null`, avoiding multi-threaded race conditions.
