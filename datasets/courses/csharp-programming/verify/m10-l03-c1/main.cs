object?[] mixed = [10, null, "hello", 25, "", "world"];
int sum = 0;
foreach (var item in mixed)
{
    if (item is int n) sum += n;
    else if (item is string { Length: > 0 } s) Console.WriteLine($"Text: {s.ToUpperInvariant()}");
}
Console.WriteLine($"Int sum: {sum}");

var pipe = new ITextRule[] { new TrimRule(), new ReplaceRule(' ', '_'), new UpperRule() };
string text = "  hello c# 12  ";
foreach (var r in pipe) text = r.Apply(text);
Console.WriteLine($"Ex2: [{text}]");

string HandleCmd(string[] args) => args switch
{
    ["help"] => "Show help",
    ["add", var title] => $"Add '{title}'",
    ["set", var key, var val] => $"Set {key}={val}",
    _ => "Unknown command"
};
Console.WriteLine(HandleCmd(["add", "Write tests"]));
Console.WriteLine(HandleCmd(["set", "port", "8080"]));

decimal Surcharge(Shipment s) => s switch
{
    { Zone: "INTL", Express: true } => 45m,
    { Zone: "INTL" } => 25m,
    { WeightKg: > 10m, Express: true } => 20m,
    { Express: true } => 12m,
    _ => 0m
};
Console.WriteLine($"Ex5 intl express: {Surcharge(new Shipment("INTL", 2m, true))}");

public interface ITextRule { string Apply(string input); }
public sealed class TrimRule : ITextRule { public string Apply(string s) => s.Trim(); }
public sealed class UpperRule : ITextRule { public string Apply(string s) => s.ToUpperInvariant(); }
public sealed class ReplaceRule(char from, char to) : ITextRule { public string Apply(string s) => s.Replace(from, to); }
public record Shipment(string Zone, decimal WeightKg, bool Express);
