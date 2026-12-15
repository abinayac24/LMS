## Learning objectives

By the end of this lesson you will be able to:

- inject .NET 8's `TimeProvider` abstraction so expiration and scheduling logic becomes 100% deterministic in tests,
- build an Arrange-Act-Assert unit test suite verifying happy paths, boundary cases, and expected exceptions,
- separate pure business rules from transport/database code so tests run in milliseconds.

## Guided exercises

1. **Pure unit test runner (`AssertEqual` & `AssertThrows<T>`)**: Test a `CouponService` across active percentage discounts (`SAVE20` reducing `100m` to `80m`), expired timestamps throwing `InvalidOperationException`, and negative purchase totals rejecting inputs via `ArgumentOutOfRangeException`. Writing thin local assertion helpers lets you practice Arrange-Act-Assert discipline anywhere in plain .NET 8 before scaling up to xUnit or NUnit test projects.
2. **Deterministic clock via `TimeProvider`**: Inject .NET 8's built-in `TimeProvider` abstract base class (backed by a lightweight `FixedClock` subclass in tests) into `CouponService` instead of calling `DateTimeOffset.UtcNow` directly. Now expiry checks execute instantaneously and deterministically across timezones without `Task.Delay` or flaky CI clock skew.
3. **Clear failure diagnostics**: Always report both expected and actual values inside assertion failure messages so regressions pinpoint broken invariants immediately.

## Real-world application and common mistakes

Calling `DateTime.UtcNow` directly inside business services forces developers to sprinkle brittle `Thread.Sleep` waits or ugly conditional `#if TEST` hacks into production code! Injecting `TimeProvider` (using `TimeProvider.System` in production DI registration and a fake clock in tests) keeps scheduling, rate-limiter, token-expiry, and subscription-billing tests sub-millisecond and rock-solid. Always validate that tests also cover invalid boundaries rather than only happy paths, and keep test cases independent so failures never cascade between assertions.

#### Example: AAA unit tests with FakeTimeProvider and exception assertions

```csharp
var tests = new List<(string Name, Action Run)>
{
    ("Valid coupon succeeds before expiry", () =>
    {
        var clock = new FixedClock(new DateTimeOffset(2026, 6, 1, 12, 0, 0, TimeSpan.Zero));
        var service = new CouponService(clock);
        var expires = new DateTimeOffset(2026, 6, 10, 0, 0, 0, TimeSpan.Zero);
        AssertEqual(80m, service.Apply("SAVE20", 100m, 0.20m, expires));
    }),
    ("Expired coupon throws InvalidOperationException", () =>
    {
        var clock = new FixedClock(new DateTimeOffset(2026, 6, 15, 0, 0, 0, TimeSpan.Zero));
        var service = new CouponService(clock);
        var expires = new DateTimeOffset(2026, 6, 10, 0, 0, 0, TimeSpan.Zero);
        AssertThrows<InvalidOperationException>(() => service.Apply("SAVE20", 100m, 0.20m, expires));
    }),
    ("Negative price throws ArgumentOutOfRangeException", () =>
    {
        var clock = new FixedClock(DateTimeOffset.UnixEpoch);
        var service = new CouponService(clock);
        AssertThrows<ArgumentOutOfRangeException>(() => service.Apply("X", -5m, 0.10m, DateTimeOffset.MaxValue));
    }),
};

int passed = 0;
foreach (var (name, run) in tests)
{
    run();
    passed++;
    Console.WriteLine($"[PASS] {name}");
}
Console.WriteLine($"Tests passed: {passed}/{tests.Count}");

static void AssertEqual<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual))
        throw new Exception($"Expected {expected}, got {actual}");
}

static void AssertThrows<TEx>(Action act) where TEx : Exception
{
    try { act(); }
    catch (TEx) { return; }
    throw new Exception($"Expected {typeof(TEx).Name} to be thrown");
}

public sealed class FixedClock(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now;
}

public sealed class CouponService(TimeProvider clock)
{
    public decimal Apply(string code, decimal amount, decimal rate, DateTimeOffset expiresUtc)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(code);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(amount);
        if (clock.GetUtcNow() > expiresUtc)
            throw new InvalidOperationException("Coupon expired.");
        return Math.Round(amount * (1m - rate), 2);
    }
}
```

Expected output:

```text
[PASS] Valid coupon succeeds before expiry
[PASS] Expired coupon throws InvalidOperationException
[PASS] Negative price throws ArgumentOutOfRangeException
Tests passed: 3/3
```

- Subclassing .NET 8's built-in `TimeProvider` gives tests full control over `GetUtcNow()` without external mocking libraries or flaky `Thread.Sleep` calls.
