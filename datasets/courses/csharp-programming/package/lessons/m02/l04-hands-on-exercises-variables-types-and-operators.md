## Learning objectives

- Choose appropriate types for real data.
- Convert between text and numbers safely.
- Write correct arithmetic, including integer division, remainders and rounding.

Try each exercise before reading its solution. Every solution sets the invariant culture so that numbers print the
same way everywhere.

## Exercise 1 (beginner): temperature converter

Store a temperature of 25 degrees Celsius in a `double` and print it in Fahrenheit (`F = C * 9 / 5 + 32`) and
Kelvin (`K = C + 273.15`), both with two decimals.

## Exercise 2 (intermediate): seconds to hours, minutes and seconds

Given `int totalSeconds = 7385;`, print `7385 s = 2 h 3 min 5 s` using only `/` and `%`.

## Exercise 3 (intermediate): safe input

Read a quantity from the input. If it is a valid whole number between 1 and 99, print the cost at 2.49 per item
(`decimal`), otherwise print `Invalid quantity`. The recorded run uses the input `12`.

## Exercise 4 (advanced): savings growth

A deposit of 1000.00 earns 4% interest per year, added at the end of each year. Print the balance after each of
three years with two decimals, then the total interest earned. Use `decimal` and a `for` loop (loops are covered
fully in module 3).

## Exercise 5 (debugging): the wrong average

This program should print `Average: 7.5`, but prints `Average: 7`. Explain why and fix it.

```csharp
int sum = 15;
int count = 2;
double average = sum / count;
Console.WriteLine($"Average: {average}");
```

## Exercise 6 (real-world scenario): electricity bill

A supplier charges a standing charge of 5.00 per month, 0.15 per kWh for the first 100 kWh and 0.20 per kWh above
that. A household used 345 kWh. Print the two energy charges, the standing charge and the total with two
decimals, using `decimal`, `const` for the tariff values and `Math.Min`/`Math.Max` to split the usage.

#### Example: Solution 1: temperature converter

```csharp
using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

double celsius = 25;
double fahrenheit = celsius * 9 / 5 + 32;
double kelvin = celsius + 273.15;

Console.WriteLine($"{celsius:F2} C = {fahrenheit:F2} F");
Console.WriteLine($"{celsius:F2} C = {kelvin:F2} K");
```

Expected output:

```text
25.00 C = 77.00 F
25.00 C = 298.15 K
```

`celsius` is a `double`, so `celsius * 9 / 5` is computed in floating point (evaluated left to right: 225 / 5 = 45). Writing `9 / 5 * celsius` with integers would give `1 * celsius`, a classic bug.

#### Example: Solution 2: seconds to hours, minutes and seconds

```csharp
int totalSeconds = 7385;

int hours = totalSeconds / 3600;
int minutes = totalSeconds % 3600 / 60;
int seconds = totalSeconds % 60;

Console.WriteLine($"{totalSeconds} s = {hours} h {minutes} min {seconds} s");
```

Expected output:

```text
7385 s = 2 h 3 min 5 s
```

- 7385 / 3600 is 2 whole hours; 7385 % 3600 leaves 185 seconds.
- `%` and `/` have the same precedence and run left to right, so `totalSeconds % 3600 / 60` is `185 / 60` = 3.
- 7385 % 60 is 5 remaining seconds.

#### Example: Solution 3: safe quantity input

```csharp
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
```

Input used for this run:

```text
12
```

Expected output:

```text
Quantity:
12 x 2.49 = 29.88
```

- `TryParse` and the range checks are joined with `&&`; if parsing fails, the range checks are skipped.
- `quantity * UnitPrice` multiplies an `int` by a `decimal`; the `int` is converted implicitly to `decimal`.
- Try the inputs `0`, `100`, `abc` and an empty line: each prints `Invalid quantity`.

#### Example: Solution 4: savings growth

```csharp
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
```

Expected output:

```text
Year 1:    1040.00
Year 2:    1081.60
Year 3:    1124.86
Interest:     124.86
```

- `decimal` keeps the exact values 1040, 1081.6 and 1124.864; `F2` rounds only for display.
- `balance += balance * Rate` adds this year's interest to the balance (compound interest).
- `{balance,10:F2}` right-aligns in 10 characters so the columns line up.

#### Example: Solution 5: the corrected average

```csharp
int sum = 15;
int count = 2;
double average = (double)sum / count;
Console.WriteLine($"Average: {average}");
```

Expected output:

```text
Average: 7.5
```

`sum / count` divides two `int`s, giving `7`, and only then is the result converted to `double`. Casting one operand before dividing makes the division fractional.

#### Example: Solution 6: electricity bill

```csharp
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
```

Expected output:

```text
 100 kWh x 0.15 =   15.00
 245 kWh x 0.20 =   49.00
Standing charge      =    5.00
Total                =   69.00
```

- `Math.Min` caps the low band at 100 kWh; `Math.Max(..., 0)` prevents a negative high band for small usage.
- All money values are `decimal` and all tariff values are `const`, so changing a tariff is a one-line edit.
- Check the result by hand: 100 x 0.15 = 15, 245 x 0.20 = 49, plus 5 = 69.
