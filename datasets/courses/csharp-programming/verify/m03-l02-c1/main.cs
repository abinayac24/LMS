// Sum odd numbers below 10 using continue
int oddSum = 0;
for (int i = 1; i < 10; i++)
{
    if (i % 2 == 0) continue;
    oddSum += i;
}
Console.WriteLine($"Odd sum 1..9: {oddSum}");

// Euclid GCD with while
int a = 84, b = 36;
while (b != 0)
{
    (a, b) = (b, a % b);
}
Console.WriteLine($"GCD(84, 36) = {a}");

// Search with foreach and break
string[] tags = ["beta", "sql", "dotnet", "cloud"];
foreach (string t in tags)
{
    if (t.StartsWith("dot"))
    {
        Console.WriteLine($"Found tag: {t}");
        break;
    }
}
