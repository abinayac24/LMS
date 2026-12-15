int[] firstWeek = [3, 5, 2];
int[] secondWeek = [4, 6];
int[] all = [.. firstWeek, .. secondWeek, 1];
List<string> colours = ["red", "green"];
colours.Add("blue");
HashSet<int> unique = [1, 2, 2, 3, 3, 3];
int[] empty = [];

Console.WriteLine($"all: {string.Join(", ", all)} (length {all.Length})");
Console.WriteLine($"colours: {string.Join(", ", colours)}");
Console.WriteLine($"unique count: {unique.Count}");
Console.WriteLine($"empty length: {empty.Length}");

var stock = new Dictionary<string, int> { { "apples", 10 }, { "pears", 4 } };
stock["plums"] = 7;
int totalFruit = 0;
foreach (int amount in stock.Values)
{
    totalFruit += amount;
}
Console.WriteLine($"fruit kinds: {stock.Count}, total pieces: {totalFruit}");
