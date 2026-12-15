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

#### Example: Solutions 1, 2 & 5: Retry<Func>, Thermostat event and IDisposable unsubscriber

```csharp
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
```

Expected output:

```text
Ex1: connected in 3 tries
Ex2 Overheated: 33.5C (limit 30.0C)
Ex5 msg: hello
```

- `SimpleBus.Subscribe` returns an `IDisposable` unsubscriber so `using (...)` detaches the handler cleanly on scope exit.
