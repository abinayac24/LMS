## Learning objectives

- Combine input, parsing, `decimal` arithmetic, constants, rounding and aligned formatting in one program.

The program reads its data from standard input, as a till would receive it from a scanner. Run it with
`dotnet run < items.txt`, or type the nine lines by hand.

## Assignment: Shopping Bill Calculator

A small shop needs a bill for three items. For each item the input gives the name, the unit price and the quantity on separate lines. Print an aligned bill with a 10% discount when the subtotal is above 50.00 and 20% VAT on the discounted amount.

### Requirements

1. Read three items (name, price, quantity) with `Console.ReadLine()`; parse prices as `decimal` with `CultureInfo.InvariantCulture` and quantities with `int.Parse`.
2. Use `const` for the discount rate (0.10), the discount threshold (50) and the VAT rate (0.20).
3. Print a header `Item / Qty / Price / Line` and one line per item: name left-aligned in 10 characters, quantity right-aligned in 5, price and line total right-aligned in 10 with 2 decimals.
4. Print separators of 35 dashes before and after the items.
5. Round the discount and the VAT to cents with `MidpointRounding.AwayFromZero`.
6. Print Subtotal, Discount (as a negative amount), After discount, VAT and TOTAL, label left-aligned in 25 characters and amount right-aligned in 10 with 2 decimals.
7. Set the invariant culture so the output is identical on every machine.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct input reading and parsing (decimal, invariant culture) | 20 |
| Correct calculations: line totals, subtotal, discount rule, VAT, total | 30 |
| Rounding to cents with AwayFromZero | 10 |
| Output layout exactly as specified | 20 |
| Constants instead of magic numbers, meaningful names | 10 |
| Code readability and comments | 10 |

### Hints

- `decimal.Parse(Console.ReadLine() ?? "0", CultureInfo.InvariantCulture)` parses a price.
- `Math.Round(value, 2, MidpointRounding.AwayFromZero)` rounds to cents.
- A `for` loop running three times avoids writing the reading code three times.
- Check by hand: 14.00 + 12.00 + 34.99 = 60.99, so the discount applies.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Shopping bill calculator

```csharp
using System.Globalization;

CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
CultureInfo inv = CultureInfo.InvariantCulture;

const decimal DiscountRate = 0.10m;
const decimal DiscountThreshold = 50m;
const decimal VatRate = 0.20m;
string separator = new string('-', 35);

Console.WriteLine($"{"Item",-10}{"Qty",5}{"Price",10}{"Line",10}");
Console.WriteLine(separator);

decimal subtotal = 0m;
for (int i = 0; i < 3; i++)
{
    string name = Console.ReadLine() ?? "";
    decimal price = decimal.Parse(Console.ReadLine() ?? "0", inv);
    int quantity = int.Parse(Console.ReadLine() ?? "0");

    decimal lineTotal = price * quantity;
    subtotal += lineTotal;
    Console.WriteLine($"{name,-10}{quantity,5}{price,10:F2}{lineTotal,10:F2}");
}
Console.WriteLine(separator);

// The discount applies only above the threshold.
decimal discount = subtotal > DiscountThreshold
    ? Math.Round(subtotal * DiscountRate, 2, MidpointRounding.AwayFromZero)
    : 0m;
decimal afterDiscount = subtotal - discount;
decimal vat = Math.Round(afterDiscount * VatRate, 2, MidpointRounding.AwayFromZero);
decimal total = afterDiscount + vat;

Console.WriteLine($"{"Subtotal",-25}{subtotal,10:F2}");
Console.WriteLine($"{"Discount (10%)",-25}{-discount,10:F2}");
Console.WriteLine($"{"After discount",-25}{afterDiscount,10:F2}");
Console.WriteLine($"{"VAT (20%)",-25}{vat,10:F2}");
Console.WriteLine($"{"TOTAL",-25}{total,10:F2}");
```

Input used for this run:

```text
Notebook
3.50
4
Pen
1.20
10
Backpack
34.99
1
```

Expected output:

```text
Item        Qty     Price      Line
-----------------------------------
Notebook      4      3.50     14.00
Pen          10      1.20     12.00
Backpack      1     34.99     34.99
-----------------------------------
Subtotal                      60.99
Discount (10%)                -6.10
After discount                54.89
VAT (20%)                     10.98
TOTAL                         65.87
```

- The loop reads three lines per item and keeps a running `subtotal`.
- 60.99 > 50, so the discount is 6.099 rounded to 6.10; 54.89 x 0.20 = 10.978 rounds to 10.98.
- Rounding each step to cents means the printed lines add up exactly: 54.89 + 10.98 = 65.87.
- The conditional operator `? :` (module 3) chooses between the discount and zero.
