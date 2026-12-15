var stock = new Dictionary<string, int>
{
    ["bolts"] = 120,
    ["nuts"] = 30,
    ["washers"] = 0,
    ["screws"] = 75,
};
var minimum = new Dictionary<string, int>
{
    ["bolts"] = 50,
    ["nuts"] = 40,
    ["washers"] = 25,
    ["screws"] = 75,
};

Console.WriteLine($"{"Item",-10}{"Stock",6}{"Min",6}  Status");
var toOrder = new List<string>();
foreach (KeyValuePair<string, int> item in stock)
{
    int min = minimum[item.Key];
    string status = item.Value == 0 ? "OUT OF STOCK" : item.Value < min ? "REORDER" : "ok";
    Console.WriteLine($"{item.Key,-10}{item.Value,6}{min,6}  {status}");
    if (item.Value < min)
    {
        toOrder.Add(item.Key);
    }
}

Console.WriteLine();
Console.WriteLine("Purchase orders:");
int totalUnits = 0;
foreach (string name in toOrder)
{
    int quantity = minimum[name] * 2 - stock[name];
    totalUnits += quantity;
    Console.WriteLine($"- order {quantity} x {name}");
}
Console.WriteLine($"Total units to order: {totalUnits}");
