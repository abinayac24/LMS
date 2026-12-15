using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

const decimal Deposit = 1000.00m;
const decimal Rate = 0.04m;

decimal balance = Deposit;
for (int year = 1; year <= 3; year++)
{
    balance += balance * Rate;
    Console.WriteLine($"Year {year}: {balance,10:F2}");
}
Console.WriteLine($"Interest: {balance - Deposit,10:F2}");
