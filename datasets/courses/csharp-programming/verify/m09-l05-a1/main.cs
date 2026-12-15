var inv = new Invoice("INV-2026-01");
inv.Add(new ProductCharge("USB-C Dock", 2, 12900));
inv.Add(new HourlyServiceCharge("Architecture Review", 3, 15000));
inv.Add(new CreditAdjustment("Loyalty Credit", 5000));
inv.Print();

public abstract class BillingItem(string description)
{
    public string Description { get; } = description;
    public abstract long SubtotalCents();
    public virtual long TaxCents() => SubtotalCents() > 0 ? (SubtotalCents() * 10 + 50) / 100 : 0;
    public long TotalCents() => SubtotalCents() + TaxCents();
    public override string ToString()
        => $"{Description,-24} sub={SubtotalCents() / 100m,8:F2} tax={TaxCents() / 100m,6:F2} total={TotalCents() / 100m,8:F2}";
}

public sealed class ProductCharge(string desc, int qty, long unitCents) : BillingItem(desc)
{
    public override long SubtotalCents() => qty * unitCents;
}

public sealed class HourlyServiceCharge(string desc, int hours, long rateCents) : BillingItem(desc)
{
    public override long SubtotalCents() => hours * rateCents;
    public override long TaxCents() => 0;
}

public sealed class CreditAdjustment(string desc, long creditCents) : BillingItem(desc)
{
    public override long SubtotalCents() => -Math.Abs(creditCents);
}

public sealed class Invoice(string number)
{
    private readonly List<BillingItem> _lines = [];
    public void Add(BillingItem item) => _lines.Add(item);
    public long GrandTotalCents() => Math.Max(0, _lines.Sum(l => l.TotalCents()));
    public void Print()
    {
        Console.WriteLine($"Invoice {number}");
        foreach (var l in _lines) Console.WriteLine("  " + l);
        Console.WriteLine($"Grand Total: {GrandTotalCents() / 100m:F2}");
    }
}
