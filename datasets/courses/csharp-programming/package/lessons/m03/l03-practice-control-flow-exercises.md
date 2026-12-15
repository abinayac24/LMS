## Learning objectives

By the end of this practice lesson you will be able to:

- implement classic branching and loop algorithms (`FizzBuzz`, prime testing, tiered fees),
- replace verbose `if/else` ladders with clean C# `switch` expressions,
- diagnose stray loop semicolons and off-by-one bounds bugs.

## Exercise 1 (beginner): Tiered shipping calculator

Compute shipping fee using a `switch` expression on package weight (`<= 1 kg` -> `5.00m`, `<= 5 kg` -> `12.00m`, `<= 20 kg` -> `25.00m`, else `40.00m`).

## Exercise 2 (intermediate): Prime numbers under 30

Use nested `for` loops testing divisors up to `d * d <= n` to collect all primes below 30.

## Exercise 3 (intermediate): FizzBuzz 1..15

Print numbers `1..15`, replacing multiples of 3 with `"Fizz"`, 5 with `"Buzz"`, and both with `"FizzBuzz"`.

## Exercise 4 (debugging): Stray semicolon after while/for

```csharp
int i = 0;
while (i < 3) ;
{
    Console.WriteLine(i);
    i++;
}
```

The semicolon after `while (i < 3)` acts as an empty infinite loop body! Remove the `;` so the `{ ... }` block is the loop body.

## Exercise 5 (advanced): Real-world scenario, tiered electricity bill

Charge `0.12m` for the first 100 kWh, `0.16m` for the next 200 kWh, and `0.22m` above 300 kWh across sample households. Split consumption strictly into capped slab increments (`Math.Min(kwh, 100)`, `Math.Max(0, Math.Min(kwh - 100, 200))`, and `Math.Max(0, kwh - 300)`) so negative bracket counts never slip in and progressive billing brackets stay transparent.

## Walkthrough & verification tips

Before clicking run, trace each sample manually:
- For `ShippingFee(3.2)`, verify `<= 1.0` fails and `<= 5.0` matches first, returning `12.00`.
- For primes under 30, trace why starting `d` at `2` and stopping at `d * d <= n` excludes `1` while cutting divisor checks from $O(n)$ down to $O(\sqrt{n})$.
- Notice in FizzBuzz that matching tuple patterns `(true, true)`, `(true, false)`, and `(false, true)` guarantees exact precedence regardless of how later clauses are ordered, keeping every branch clear and self-documenting.

#### Example: Solutions 1, 2, 3 & 5: shipping switch, primes, FizzBuzz and tariff

```csharp
decimal ShippingFee(double kg) => kg switch
{
    <= 1.0 => 5.00m,
    <= 5.0 => 12.00m,
    <= 20.0 => 25.00m,
    _ => 40.00m
};
Console.WriteLine($"Shipping 3.2kg: {ShippingFee(3.2):F2}, 25kg: {ShippingFee(25):F2}");

var primes = new List<int>();
for (int n = 2; n < 30; n++)
{
    bool prime = true;
    for (int d = 2; d * d <= n; d++)
    {
        if (n % d == 0) { prime = false; break; }
    }
    if (prime) primes.Add(n);
}
Console.WriteLine("Primes < 30: " + string.Join(", ", primes));

var fb = new List<string>();
for (int i = 1; i <= 15; i++)
{
    fb.Add((i % 3 == 0, i % 5 == 0) switch
    {
        (true, true) => "FizzBuzz",
        (true, false) => "Fizz",
        (false, true) => "Buzz",
        _ => i.ToString()
    });
}
Console.WriteLine(string.Join(" ", fb));

decimal ElectricBill(int kwh)
{
    int t1 = Math.Min(kwh, 100);
    int t2 = Math.Max(0, Math.Min(kwh - 100, 200));
    int t3 = Math.Max(0, kwh - 300);
    return t1 * 0.12m + t2 * 0.16m + t3 * 0.22m;
}
Console.WriteLine($"Bill 350 kWh: {ElectricBill(350):F2}");
```

Expected output:

```text
Shipping 3.2kg: 12.00, 25kg: 40.00
Primes < 30: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29
1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz
Bill 350 kWh: 55.00
```

- Tuple pattern `(i % 3 == 0, i % 5 == 0)` in a `switch` expression makes FizzBuzz declarative and impossible to misorder.
