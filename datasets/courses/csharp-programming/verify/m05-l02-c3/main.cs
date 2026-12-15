var prices = new Dictionary<string, decimal>
{
    ["coffee"] = 2.50m,
    ["tea"] = 1.80m,
};

prices["muffin"] = 3.25m;               // adds a new key
prices["tea"] = 1.95m;                  // replaces the existing value
bool added = prices.TryAdd("coffee", 9.99m);
Console.WriteLine($"TryAdd coffee again: {added}");
Console.WriteLine($"coffee still costs {prices["coffee"]:F2}");

if (prices.TryGetValue("juice", out decimal juicePrice))
{
    Console.WriteLine($"Juice: {juicePrice:F2}");
}
else
{
    Console.WriteLine("Juice is not on the menu.");
}

try
{
    decimal cake = prices["cake"];
    Console.WriteLine(cake);
}
catch (KeyNotFoundException)
{
    Console.WriteLine("Reading prices[\"cake\"] threw KeyNotFoundException.");
}

bool wasRemoved = prices.Remove("muffin");
Console.WriteLine($"Removed muffin: {wasRemoved}, entries left: {prices.Count}");

var names = new List<string>(prices.Keys);
names.Sort(StringComparer.Ordinal);
foreach (string name in names)
{
    Console.WriteLine($"{name}: {prices[name]:F2}");
}
