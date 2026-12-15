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
