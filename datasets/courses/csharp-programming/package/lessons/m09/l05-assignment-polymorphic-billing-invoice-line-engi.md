## Learning objectives

- design an `abstract class BillingItem` hierarchy with polymorphic `CalculateCents()`, `Describe()`, and `sealed` concrete line items,
- override `ToString()` cleanly and compute itemized + total invoice billing without `if/switch` type checks,
- prevent negative totals and handle edge cases accurately.

## Design notes and edge cases

Implement `abstract class BillingItem(string Description)` with `abstract long SubtotalCents()`, `virtual long TaxCents() => ...`, and `long TotalCents() => SubtotalCents() + TaxCents()`. Create three concrete `sealed` subclasses: `ProductCharge(desc, qty, unitCents)`, `HourlyServiceCharge(desc, hours, rateCents)` (exempt from tax via an `override` returning `0`), and `CreditAdjustment(desc, creditCents)` (a negative adjustment clamped safely inside `Invoice.GrandTotalCents()` so the final invoice total never drops below `0`). Validate positive quantities, hours, and credit amounts in constructors cleanly using `ArgumentOutOfRangeException`, and override `ToString()` once in the base `BillingItem` class so every line renders aligned columns uniformly.

## Assignment: Polymorphic billing line engine

Implement `abstract class BillingItem` with `ProductCharge`, `HourlyServiceCharge`, and `CreditAdjustment` subclasses and render a formatted invoice summary.

### Requirements

1. `BillingItem` is `abstract` with `abstract long SubtotalCents()`, `virtual long TaxCents()` (10% rounded), and concrete `long TotalCents()`.
2. `ProductCharge` multiplies `qty * unitCents` (validate positive inputs).
3. `HourlyServiceCharge` overrides `TaxCents()` to `0` (tax-exempt consulting service) and computes `hours * rateCents`.
4. `CreditAdjustment` returns `-creditCents` with `0` tax, and `Invoice.GrandTotalCents()` clamps the final invoice total at `>= 0`.
5. Override `ToString()` on `BillingItem` cleanly and print an itemized invoice across all three types.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Abstract BillingItem & virtual TaxCents | 25 |
| Three sealed concrete subclasses | 30 |
| Credit clamping at >= 0 in Invoice | 20 |
| ToString override & formatted output | 15 |
| Zero compiler warnings | 10 |

### Hints

- Store `decimal` or integer `long` cents (`(SubtotalCents() * 10 + 50) / 100`) so tax rounding never loses precision.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Polymorphic billing reference solution

```csharp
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
```

Expected output:

```text
Invoice INV-2026-01
  USB-C Dock               sub=  258.00 tax= 25.80 total=  283.80
  Architecture Review      sub=  450.00 tax=  0.00 total=  450.00
  Loyalty Credit           sub=  -50.00 tax=  0.00 total=  -50.00
Grand Total: 683.80
```

- `HourlyServiceCharge` overrides `TaxCents()` to `0`, while `ProductCharge` inherits the base 10% tax calculation cleanly.
