from h import C, L, M, Q, S, links

L1 = L("Delegates (`Func`, `Action`, `Predicate`) and Lambda Expressions", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- pass behaviour as values using built-in generic delegates (`Action`, `Func<T, TResult>`, `Predicate<T>`),
- write concise lambda expressions `(x, y) => x + y` and understand variable capture in closures,
- build higher-order helper pipelines (`Filter`, `Retry`, `Pipeline`) cleanly without defining redundant custom delegate types.

## Built-in delegates: `Action` and `Func`

You rarely need to declare custom `delegate` types in modern C# because .NET provides standard ones:
- **`Action<T1, ...>`**: returns `void` (up to 16 input parameters).
- **`Func<T1, ..., TResult>`**: returns `TResult` (the **last** type argument is always the return type!).
- **`Predicate<T>`**: equivalent to `Func<T, bool>`, used by `List<T>.Find` / `RemoveAll`.

## Lambda closures and the loop-capture pitfall

A lambda expression `(x) => x * factor` captures outer variables (`factor`) by **variable reference**, not value! Just like JavaScript `var`, capturing a `for`-loop counter directly inside a lambda causes every lambda to see the final counter value unless you copy it to a loop-local variable (`int copy = i;`) or use `foreach` (which creates a fresh variable per iteration in C# 5+).

## Real-world application and common mistakes

Retry middleware, validation rules, LINQ predicates (`Where`, `Select`), and dependency factories (`Func<IService>`) rely heavily on `Func` and `Action` delegates so behavior composes cleanly without tiny single-method classes everywhere.

Common mistakes to watch carefully:
- Reversing `Func` type parameters (`Func<bool, int>` means `(bool) -> int`, NOT `(int) -> bool` — the return type is always LAST!).
- Capturing a mutating `for`-loop index variable `i` directly inside deferred lambdas instead of copying `int captured = i;` inside each iteration.
- Holding strong delegate closures over short-lived controllers or UI components from long-lived singletons without unsubscribing.
""", code=[
    C("Action, Func pipelines and closure loop-variable safety", r"""
Func<decimal, decimal> addTax = p => p * 1.10m;
Func<decimal, decimal> round2 = p => Math.Round(p, 2);

var prices = new List<decimal> { 10m, 25.55m, 40m };
var finalPrices = TransformAll(prices, p => round2(addTax(p)));
Console.WriteLine("Taxed: " + string.Join(", ", finalPrices.Select(x => x.ToString("F2"))));

// Loop capture safe with loop-local copy
var actions = new List<Action>();
for (int i = 0; i < 3; i++)
{
    int captured = i;
    actions.Add(() => Console.Write($"{captured} "));
}
foreach (var act in actions) act();
Console.WriteLine();

static List<TOut> TransformAll<TIn, TOut>(IEnumerable<TIn> items, Func<TIn, TOut> map)
{
    var result = new List<TOut>();
    foreach (var item in items) result.Add(map(item));
    return result;
}
""", output=r"""
Taxed: 11.00, 28.10, 44.00
0 1 2 
""", explain=r"""
- Copying `int captured = i;` inside the `for` body gives each lambda its own distinct variable (`0 1 2` instead of `3 3 3`).
"""),
], links=links("delegates", "lambdas"))

L2 = L("Events (`event EventHandler<T>`) and Publisher-Subscriber Design", 50, r"""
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
""", code=[
    C("Standard EventHandler<T> publisher-subscriber with safe ?.Invoke", r"""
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
""", output=r"""
[ALERT] USB-1 low: 3 left
[EMAIL] Reorder USB-1!
[EMAIL] Reorder USB-1!
""", explain=r"""
- Storing `logAlert` in a variable lets us cleanly detach it later with `monitor.StockLow -= logAlert;`.
- Notice `StockLow?.Invoke(...)` copies the delegate reference atomically before checking `null`, avoiding multi-threaded race conditions.
"""),
], links=links("events", "delegates"))

PRACTICE = L("Practice: Delegates, Lambdas and Events", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- compose middleware/retry helpers using `Func<T>` and `Action`,
- build publisher/subscriber models with `event EventHandler<T>` and clean `-=` teardown,
- diagnose loop-variable closure bugs and un-unsubscribed event leaks.

## Exercise 1 (beginner): Retry helper with `Func<T>`

Write `T Retry<T>(Func<T> action, int maxAttempts)` that retries on `InvalidOperationException` and logs each attempt.

## Exercise 2 (intermediate): Event-driven `Thermostat`

Create `Thermostat(double maxTemp)` raising `Overheated` (`EventHandler<TempArgs>`) whenever `SetTemp(double t)` exceeds `maxTemp`.

## Exercise 3 (intermediate): `Func` composition pipeline

Chain `Func<string, string>` steps dynamically using `Aggregate` or a loop (`Trim -> Lower -> Replace`).

## Exercise 4 (debugging): Captured `for` variable bug

```csharp
var printers = new List<Func<int>>();
for (int i = 1; i <= 3; i++) printers.Add(() => i * 10);
Console.WriteLine(string.Join(", ", printers.Select(f => f()))); // BUG: prints 40, 40, 40!
```

All three lambdas captured the single loop variable `i`, which ends at `4`. Declare `int val = i;` inside the loop and capture `val`!

## Exercise 5 (advanced): Real-world scenario, disposable event subscription

Return an `IDisposable` token from a `Subscribe(...)` helper so `using var sub = bus.Subscribe(...)` unsubscribes automatically on scope exit. Returning a disposable token (popularized by `IObservable<T>` and reactive extensions) eliminates forgotten `-=` cleanup even when exceptions unwind mid-method!

## Walkthrough and engineering takeaways

- In Exercise 1 (`Retry<T>`), pairing `catch (InvalidOperationException) when (i < maxAttempts)` cleanly limits retries to expected transient failures and stops on the final attempt instead of swallowing permanent errors.
- In Exercise 2 (`Thermostat`), passing custom immutable `TempArgs : EventArgs` keeps subscribers decoupled from internal thermostat fields while communicating both measured temperature and configured limit cleanly.
- In Exercise 4, copying loop variables inside `for` guarantees every lambda closes over a unique slot rather than sharing the post-loop index. Checking both subscription and unsubscription paths verifies no duplicate alerts or memory leaks occur across multiple publishes.
""", code=[
    C("Solutions 1, 2 & 5: Retry<Func>, Thermostat event and IDisposable unsubscriber", r"""
int tries = 0;
string res = Retry(() =>
{
    tries++;
    if (tries < 3) throw new InvalidOperationException($"fail #{tries}");
    return "connected";
}, 4);
Console.WriteLine($"Ex1: {res} in {tries} tries");

var therm = new Thermostat(30.0);
therm.Overheated += (_, e) => Console.WriteLine($"Ex2 Overheated: {e.Temp:F1}C (limit {e.Limit:F1}C)");
therm.SetTemp(25.0);
therm.SetTemp(33.5);

var bus = new SimpleBus();
using (bus.Subscribe(m => Console.WriteLine($"Ex5 msg: {m}")))
{
    bus.Publish("hello");
}
bus.Publish("after dispose (ignored)");

static T Retry<T>(Func<T> op, int maxAttempts)
{
    for (int i = 1; ; i++)
    {
        try { return op(); }
        catch (InvalidOperationException) when (i < maxAttempts) { }
    }
}

public sealed class TempArgs(double temp, double limit) : EventArgs
{
    public double Temp { get; } = temp;
    public double Limit { get; } = limit;
}

public sealed class Thermostat(double maxTemp)
{
    public event EventHandler<TempArgs>? Overheated;
    public void SetTemp(double t)
    {
        if (t > maxTemp) Overheated?.Invoke(this, new TempArgs(t, maxTemp));
    }
}

public sealed class SimpleBus
{
    public event Action<string>? Message;
    public void Publish(string msg) => Message?.Invoke(msg);
    public IDisposable Subscribe(Action<string> handler)
    {
        Message += handler;
        return new Unsub(() => Message -= handler);
    }
    private sealed class Unsub(Action onDispose) : IDisposable { public void Dispose() => onDispose(); }
}
""", output=r"""
Ex1: connected in 3 tries
Ex2 Overheated: 33.5C (limit 30.0C)
Ex5 msg: hello
""", explain=r"""
- `SimpleBus.Subscribe` returns an `IDisposable` unsubscriber so `using (...)` detaches the handler cleanly on scope exit.
"""),
])

QUIZ = L("Quiz: Delegates, Lambdas and Events", 20, r"""
## Learning objectives

- test your understanding of `Action`, `Func`, `Predicate`, lambda closures, and `event EventHandler<T>`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What is the signature of `Func<string, int, bool>`?", 2,
      "In `Func<...>`, all leading type arguments are parameters and the final type argument is the return type.",
      options=["Takes bool, returns string and int", "Takes no args, returns bool", "Takes (string, int) and returns bool", "Takes (string) and returns int"]),
    Q("truefalse", "Marking a delegate field with the `event` keyword prevents external classes from replacing all subscribers with `=` or invoking it directly.", True,
      "External callers can only use `+=` and `-=` on an `event`."),
    Q("fill", "Which thread-safe operator should you use when raising an event (`MyEvent______(this, args)`) in case there are zero subscribers?", "?.Invoke",
      "`MyEvent?.Invoke(this, args)` avoids null-reference crashes and multi-threaded check-then-call races."),
    Q("debug", "Why does `for (int i = 0; i < 3; i++) list.Add(() => i);` produce lambdas that all return `3`?",
      "C# `for` loop variables are shared across all iterations, so every lambda captures the same `i` reference; copy `int k = i;` inside the loop.",
      "`foreach` creates a fresh loop variable per iteration, whereas `for` does not."),
    Q("mcq", "Which built-in delegate represents a void-returning method taking two `int` parameters?", 0,
      "`Action<int, int>` returns `void` and accepts two `int` parameters.",
      options=["Action<int, int>", "Func<int, int>", "Predicate<int, int>", "EventHandler<int>"]),
    Q("truefalse", "If a short-lived object subscribes (`+=`) to an event on a long-lived singleton and never unsubscribes (`-=`), the short-lived object can leak memory.", True,
      "The singleton's event invocation list keeps a strong reference to the subscriber instance."),
    Q("short", "When does `Func<T, bool>` vs `Predicate<T>` matter in .NET?",
      "`List<T>.Find` / `RemoveAll` take `Predicate<T>`, whereas LINQ (`Where`, `Any`, `FirstOrDefault`) takes `Func<T, bool>`; prefer `Func<T, bool>` in new APIs for LINQ compatibility.",
      "Both represent `(T) -> bool`, though they are distinct delegate types."),
])

ASSIGN = L("Assignment: Event-Driven Order Workflow & Metric Pipeline", 55, r"""
## Learning objectives

- combine `Func` transformation steps, `Action` handlers, and `event EventHandler<T>` domain notifications in a clean order-processing workflow,
- track subscribers safely and detach handlers via `IDisposable` or `-=`,
- compute order totals through composable delegate steps without hardcoding business rules.

## Design notes and edge cases

Build an `OrderPipeline` that accepts `Func<decimal, decimal>` pricing steps (`AddPriceRule`), processes orders (`PlaceOrder(id, rawTotal)`), and raises `OrderPlaced` (`EventHandler<OrderEventArgs>`) and `HighValueOrder` events when final total `>= 500m`. Attach an audit logger and a high-value alert listener, then unsubscribe one listener via `-=` and verify subsequent events only notify active subscribers. Guard against null rules (`ArgumentNullException.ThrowIfNull`), blank order IDs, and non-positive order totals upfront so invalid data never corrupts totals or triggers false VIP alerts. Notice also how checking `total >= 500m` *after* running discounts ensures borderline orders falling below threshold do not emit noisy high-value notifications.
""", assignment={
    "title": "Event-driven order pipeline",
    "brief": "Implement `OrderPipeline` combining `Func<decimal, decimal>` pricing steps and `event EventHandler<OrderEventArgs>` notifications with clean subscribe/unsubscribe tests.",
    "requirements": [
        "Define `OrderEventArgs(string OrderId, decimal FinalTotal) : EventArgs`.",
        "`OrderPipeline` supports `AddPriceRule(Func<decimal, decimal> rule)` applied in registration order.",
        "Raise `OrderPlaced` for every valid order (`rawTotal > 0`) and `HighValueOrder` when `finalTotal >= 500m`.",
        "Validate `rawTotal <= 0` with `ArgumentOutOfRangeException.ThrowIfNegativeOrZero`.",
        "Demonstrate attaching two listeners, placing two orders, detaching one listener with `-=`, and placing a third order.",
    ],
    "rubric": [("Composable Func pricing rules", 25), ("Standard EventHandler<T> declarations", 25),
               ("Safe ?.Invoke & threshold check", 20), ("Subscribe & unsubscribe demonstration", 20),
               ("Clean output & zero warnings", 10)],
    "hints": ["Store pricing rules in a private `List<Func<decimal, decimal>>` and fold them sequentially over `rawTotal`."],
    "solution": C("Event-driven order pipeline reference solution", r"""
var pipeline = new OrderPipeline();
pipeline.AddPriceRule(p => p * 0.90m);              // 10% partner discount
pipeline.AddPriceRule(p => Math.Round(p * 1.08m, 2)); // 8% tax

EventHandler<OrderEventArgs> audit = (_, e) => Console.WriteLine($"[AUDIT] {e.OrderId}: {e.FinalTotal:F2}");
EventHandler<OrderEventArgs> vipAlert = (_, e) => Console.WriteLine($"[VIP] High-value order {e.OrderId} ({e.FinalTotal:F2})!");

pipeline.OrderPlaced += audit;
pipeline.HighValueOrder += vipAlert;

pipeline.PlaceOrder("O-101", 200m);
pipeline.PlaceOrder("O-102", 600m);

pipeline.OrderPlaced -= audit;
pipeline.PlaceOrder("O-103", 700m);

public sealed class OrderEventArgs(string orderId, decimal finalTotal) : EventArgs
{
    public string OrderId { get; } = orderId;
    public decimal FinalTotal { get; } = finalTotal;
}

public sealed class OrderPipeline
{
    private readonly List<Func<decimal, decimal>> _rules = [];
    public event EventHandler<OrderEventArgs>? OrderPlaced;
    public event EventHandler<OrderEventArgs>? HighValueOrder;

    public void AddPriceRule(Func<decimal, decimal> rule)
    {
        ArgumentNullException.ThrowIfNull(rule);
        _rules.Add(rule);
    }

    public decimal PlaceOrder(string orderId, decimal rawTotal)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(orderId);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(rawTotal);

        decimal total = rawTotal;
        foreach (var rule in _rules) total = rule(total);

        var args = new OrderEventArgs(orderId, total);
        OrderPlaced?.Invoke(this, args);
        if (total >= 500m) HighValueOrder?.Invoke(this, args);
        return total;
    }
}
""", output=r"""
[AUDIT] O-101: 194.40
[AUDIT] O-102: 583.20
[VIP] High-value order O-102 (583.20)!
[VIP] High-value order O-103 (680.40)!
""", explain=r"""
- `O-101` (`194.40`) triggers `[AUDIT]`, `O-102` (`583.20`) triggers both `[AUDIT]` and `[VIP]`, and after `OrderPlaced -= audit`, `O-103` (`680.40`) triggers only `[VIP]`.
"""),
})

MODULE = M("Delegates, Lambdas and Events", "Action, Func, Predicate, lambda closures, loop capture safety and EventHandler<T> events.", [
    S("Concepts", "Delegates, lambdas and events.", [L1, L2]),
    S("Practice", "Exercises on callbacks and events.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 13.", [QUIZ, ASSIGN]),
])
