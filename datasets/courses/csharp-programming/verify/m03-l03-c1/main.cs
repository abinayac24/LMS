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
