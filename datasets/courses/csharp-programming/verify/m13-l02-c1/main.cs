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
