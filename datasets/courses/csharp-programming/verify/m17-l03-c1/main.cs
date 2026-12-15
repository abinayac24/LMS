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
