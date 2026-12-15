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
