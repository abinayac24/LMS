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
