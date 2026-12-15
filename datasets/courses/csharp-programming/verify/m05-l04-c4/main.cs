int[] values = { 4, 8, 15 };
int sum = 0;
for (int i = 0; i < values.Length; i++)
{
    sum += values[i];
}
Console.WriteLine($"Sum: {sum}");

var names = new List<string> { "Ann", "", "Bo", "" };
int removed = names.RemoveAll(name => name == "");
Console.WriteLine($"Removed {removed} empty names: {string.Join(", ", names)}");

var codes = new List<string> { "A1", "X9", "B2", "X7" };
for (int i = codes.Count - 1; i >= 0; i--)
{
    if (codes[i].StartsWith('X'))
    {
        codes.RemoveAt(i);
    }
}
Console.WriteLine($"Codes left: {string.Join(", ", codes)}");
