using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

const decimal UnitPrice = 2.49m;

Console.Write("Quantity: ");
string? text = Console.ReadLine();

if (int.TryParse(text, out int quantity) && quantity >= 1 && quantity <= 99)
{
    decimal cost = quantity * UnitPrice;
    Console.WriteLine();
    Console.WriteLine($"{quantity} x {UnitPrice:F2} = {cost:F2}");
}
else
{
    Console.WriteLine();
    Console.WriteLine("Invalid quantity");
}
