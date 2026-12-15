## Learning objectives

By the end of this practice lesson you will be able to:

- compose services from focused interfaces (`IValidator<T>`, `IFilter`) and test them cleanly,
- write property, relational, and list patterns in `switch` expressions,
- diagnose unsafe direct casts and misordered `switch` pattern arms.

## Exercise 1 (beginner): Safe `is not null` & type pattern

Given an `object[]` holding `int`, `string`, and `null`, sum all integers and print uppercased non-empty strings using `is`.

## Exercise 2 (intermediate): Composable `ITextRule` pipeline

Create `interface ITextRule { string Apply(string input); }` with `TrimRule`, `UpperRule`, and `ReplaceRule`, and run them sequentially inside `TextPipeline`.

## Exercise 3 (intermediate): CLI command matcher with list patterns

Match `string[] args` using a `switch` expression: `["help"]`, `["add", var title]`, `["set", var k, var v]`, `_`.

## Exercise 4 (debugging): Unsafe direct cast

```csharp
object raw = 42;
string s = (string)raw; // BUG: throws InvalidCastException at runtime!
```

Replace `(string)raw` with `if (raw is string s)` (or `raw as string`), which safely handles non-matching types without throwing.

## Exercise 5 (advanced): Real-world scenario, shipping & tax pattern evaluator

Use property patterns on `record Shipment(string Zone, decimal WeightKg, bool Express)` to compute delivery surcharges cleanly. Notice how matching relational bounds right inside `{ Zone: "intl", Express: true }` reads almost like a declarative business-rules table while still running with zero heap overhead.

## Walkthrough and debugging checklist

- In Exercise 1, combining type and property matching (`item is string { Length: > 0 } s`) avoids both null references and blank strings in a single safe branch.
- In Exercise 2, chaining `ITextRule` objects in order (`TrimRule`, `ReplaceRule`, `UpperRule`) illustrates how tiny focused interface implementations assemble cleanly into reusable transformation pipelines.
- In Exercise 3, verify exact command lengths so incomplete invocations like `["add"]` fall smoothly through to `_ => "Unknown command"`.

#### Example: Solutions 1, 2, 3 & 5: type patterns, ITextRule pipeline, list patterns and Shipment

```csharp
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
```

Expected output:

```text
Text: HELLO
Text: WORLD
Int sum: 35
Ex2: [HELLO_C#_12]
Add 'Write tests'
Set port=8080
Ex5 intl express: 45
```

- `item is string { Length: > 0 } s` simultaneously verifies non-null `string` and non-empty length in one pattern!
