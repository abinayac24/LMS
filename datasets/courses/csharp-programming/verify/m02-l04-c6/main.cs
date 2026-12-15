using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

const decimal StandingCharge = 5.00m;
const decimal LowRate = 0.15m;
const decimal HighRate = 0.20m;
const int LowBandKwh = 100;

int usedKwh = 345;

int lowKwh = Math.Min(usedKwh, LowBandKwh);
int highKwh = Math.Max(usedKwh - LowBandKwh, 0);

decimal lowCharge = lowKwh * LowRate;
decimal highCharge = highKwh * HighRate;
decimal total = lowCharge + highCharge + StandingCharge;

Console.WriteLine($"{lowKwh,4} kWh x {LowRate:F2} = {lowCharge,7:F2}");
Console.WriteLine($"{highKwh,4} kWh x {HighRate:F2} = {highCharge,7:F2}");
Console.WriteLine($"Standing charge      = {StandingCharge,7:F2}");
Console.WriteLine($"Total                = {total,7:F2}");
