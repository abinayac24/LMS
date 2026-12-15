from h import C, L, M, Q, S, links

L1 = L("Interfaces, Multiple Contracts and Composition", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- define C# `interface` contracts (`IPaymentGateway`, `IRepository<T>`) and implement multiple interfaces in one class,
- use C# 8+ default interface methods safely when evolving published interfaces,
- apply **dependency injection and composition** to decouple business logic from concrete I/O implementations.

## Interfaces in C#

By convention, C# interface names start with **`I`** (`IComparable<T>`, `IDisposable`, `IEnumerable<T>`, `INotifier`). A class can inherit from only **one** base class, yet implement **any number of interfaces** (`public sealed class FileLogger : ILogger, IDisposable`).

Every member declared in an interface is implicitly `public`. Since C# 8, an interface can also supply a default body for newly added methods so existing implementations do not break, though fields/instance state still belong in classes rather than interfaces.

## Why composition + interfaces beat rigid inheritance

Suppose an `OrderProcessor` needs to charge a card and send a receipt. Rather than inheriting from `StripeClient`, accept `IPaymentGateway` and `INotifier` in `OrderProcessor`'s constructor! In production you inject `StripeGateway` and `SmtpNotifier`; in unit tests you inject tiny in-memory fakes — zero network calls needed!

## Real-world application and common mistakes

Dependency Injection containers in ASP.NET Core, logging frameworks (`ILogger`), repository layers, and plugin architectures are built around focused interfaces. Accepting `IPaymentGateway` and `INotifier` via primary constructor injection lets automated tests verify checkout orchestration cleanly with in-memory fakes instead of real credit-card networks or email relays.

Common mistakes:
- Putting 15 unrelated methods into one giant "god interface" (`IService`) instead of small focused interfaces (`IReader`, `IWriter`) — keep interfaces cohesive (Interface Segregation Principle).
- Casting unconditionally with `(ILogger)obj` instead of checking `if (obj is ILogger logger)` safely, which throws `InvalidCastException` at runtime.
- Implementing an interface privately/protectedly or with a mismatched return type, triggering compile errors.
- Reaching for `abstract class` inheritance when simple interface composition avoids tight coupling.
""", code=[
    C("Multiple interfaces and constructor dependency injection", r"""
var processor = new OrderProcessor(new CardGateway(), new ConsoleNotifier());
processor.Checkout("ORD-101", 49.90m);

public interface IPaymentGateway { bool Charge(string orderId, decimal amount); }
public interface INotifier { void Notify(string message); }

public sealed class CardGateway : IPaymentGateway
{
    public bool Charge(string orderId, decimal amount)
    {
        Console.WriteLine($"[Card] Charged {amount:F2} for {orderId}");
        return amount > 0;
    }
}

public sealed class ConsoleNotifier : INotifier
{
    public void Notify(string message) => Console.WriteLine($"[Notify] {message}");
}

public sealed class OrderProcessor(IPaymentGateway gateway, INotifier notifier)
{
    public void Checkout(string orderId, decimal amount)
    {
        if (gateway.Charge(orderId, amount))
            notifier.Notify($"Confirmed {orderId}");
    }
}
""", output=r"""
[Card] Charged 49.90 for ORD-101
[Notify] Confirmed ORD-101
""", explain=r"""
- `OrderProcessor` depends only on `IPaymentGateway` and `INotifier`, making it trivial to test with mock implementations.
"""),
], links=links("interfaces"))

L2 = L("Pattern Matching (`is`, Property, Positional and List Patterns)", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- replace unsafe `(Type)x` casts with `is` type-pattern checks (`if (shape is Circle c)`),
- match nested object properties, relational bounds, and logical `and` / `or` / `not` patterns in `switch` expressions,
- match array/span sequences using C# 11 **list patterns** (`[var first, .., var last]`).

## Modern C# pattern matching

C# pattern matching inspects both **shape/type** and **values** safely in one concise expression:

| Pattern kind | Example | Meaning |
|---|---|---|
| Type + declaration | `if (obj is string s)` | Safe check + strongly typed `s` |
| Null check | `if (user is not null)` | Guaranteed not overloaded by custom `==` |
| Property pattern | `o is { Status: "paid", Total: > 100m }` | Inspects properties cleanly |
| Logical combinators | `c is >= 'a' and <= 'z' or >= 'A' and <= 'Z'` | Composes ranges without repeating the variable |
| List pattern (C# 11) | `args is ["--port", var p]` | Matches exact length & extracts elements |

## Real-world application and common mistakes

CLI flag parsers, event routers, AST evaluators, and validation rules become dramatically shorter and less bug-prone with property and list patterns (`if (user is not null)` is even safer than `user != null` because `is not null` can never be bypassed by an overloaded `operator !=`!). Combining `is` checks with property constraints (`string { Length: > 0 } s`) replaces null checks, casts, and property reads with one compiler-verified expression.

Common mistakes to watch carefully:
- Ordering broader pattern arms before narrower ones — always put `{ Role: "admin", Active: true }` ahead of `{ Role: "admin" }` so specific rules are never shadowed!
- Forgetting that `is [var head, .. var tail]` slices an array/span cleanly only on types supporting indexing (`arrays`, `List<T>`, `Span<T>`).
""", code=[
    C("Property patterns, logical patterns and C# 11 list patterns", r"""
object[] events =
[
    new LoginEvent("Asha", true),
    new LoginEvent("Bilal", false),
    new PurchaseEvent(250m, true),
    "ping"
];

foreach (object ev in events)
{
    string msg = ev switch
    {
        LoginEvent { Success: true, User: var u } => $"Login ok: {u}",
        LoginEvent { Success: false, User: var u } => $"Login failed: {u}",
        PurchaseEvent { Vip: true, Amount: >= 100m } => "VIP high-value order",
        PurchaseEvent p => $"Order {p.Amount:F2}",
        string s when s.Length > 0 => $"Text: {s}",
        _ => "Unknown"
    };
    Console.WriteLine(msg);
}

// List patterns
int[] nums = [10, 20, 30, 40];
Console.WriteLine(nums is [10, .., 40] ? "Starts 10, ends 40" : "No match");

public record LoginEvent(string User, bool Success);
public record PurchaseEvent(decimal Amount, bool Vip);
""", output=r"""
Login ok: Asha
Login failed: Bilal
VIP high-value order
Text: ping
Starts 10, ends 40
""", explain=r"""
- `LoginEvent { Success: true, User: var u }` checks the runtime type, tests `Success`, and extracts `User` into `u` in one arm.
- `[10, .., 40]` uses the slice pattern `..` to match zero or more middle elements.
"""),
], links=links("patterns", "switchexpr"))

PRACTICE = L("Practice: Interfaces and Pattern Matching", 55, r"""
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
""", code=[
    C("Solutions 1, 2, 3 & 5: type patterns, ITextRule pipeline, list patterns and Shipment", r"""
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
""", output=r"""
Text: HELLO
Text: WORLD
Int sum: 35
Ex2: [HELLO_C#_12]
Add 'Write tests'
Set port=8080
Ex5 intl express: 45
""", explain=r"""
- `item is string { Length: > 0 } s` simultaneously verifies non-null `string` and non-empty length in one pattern!
"""),
])

QUIZ = L("Quiz: Interfaces and Pattern Matching", 20, r"""
## Learning objectives

- test your understanding of C# interfaces, composition, `is`/`as`, property patterns, and list patterns.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "How many interfaces can a single C# class implement?", 2,
      "A class can inherit from at most one base class, yet implement any number of interfaces.",
      options=["At most one", "At most two", "Any number of interfaces", "Only zero if it has a base class"]),
    Q("truefalse", "Writing `if (obj is not null)` can be bypassed if `obj`'s class overloads `operator !=`.", False,
      "Pattern matching (`is null` / `is not null`) bypasses overloaded `==` / `!=` operators and always checks true nullability."),
    Q("fill", "In C# 11 list patterns, which token matches zero or more elements (`[1, ______, 9]`)?", "..",
      "The slice pattern `..` matches any span of zero or more elements."),
    Q("mcq", "What is the safest replacement for `(Customer)obj` when `obj` might not be a `Customer`?", 1,
      "`if (obj is Customer c)` checks the type and binds `c` only when the check succeeds, avoiding `InvalidCastException`.",
      options=["(Customer)obj inside a loop", "if (obj is Customer c)", "obj.ToString()", "typeof(Customer)"]),
    Q("debug", "Why does `public class MySvc : IPay, INotify` fail to compile if `MySvc` omits one method from `INotify`?",
      "Every non-abstract class must implement all non-default members of every interface it lists.",
      "Implement every interface method with `public` visibility."),
    Q("output", "What does `new int[] { 5, 6, 7 } is [5, .. var rest]` bind `rest` to?", "[6, 7]",
      "`.. var rest` slices the remaining elements `[6, 7]`."),
    Q("short", "Explain why accepting interfaces like `IPaymentGateway` in a constructor improves testability.",
      "Tests can pass a fast deterministic in-memory fake implementing `IPaymentGateway` without hitting real payment APIs or networks.",
      "Dependency injection decouples domain logic from external I/O."),
])

ASSIGN = L("Assignment: Pluggable Command & Discount Rule Engine", 55, r"""
## Learning objectives

- combine focused interfaces (`IRule`, `IOutputSink`), composition, property patterns, and C# 11 list patterns in a cohesive engine,
- avoid rigid inheritance trees and unsafe type casts,
- handle malformed command inputs cleanly.

## Design notes and edge cases

Build a `CommandRouter` using C# 11 list patterns to parse string command arrays (`["add", sku, qty]`, `["vip", "on"|"off"]`, `["checkout"]`) alongside a `PricingEngine` composed of `IOrderRule` rules (`BulkDiscountRule`, `VipRule`) and an `IReceiptSink` output target. Validate malformed commands, negative or zero item quantities (`when int.TryParse(...) && qty > 0`), and unknown subcommands safely without crashing the input loop. Testing with an in-memory `BufferedSink` confirms both emitted log lines and final order state deterministically, showing how constructor dependency injection decouples business rules cleanly from `Console.WriteLine`.
""", assignment={
    "title": "Pluggable command & rule engine",
    "brief": "Implement `IOrderRule`, `IReceiptSink`, `PricingEngine`, and a list-pattern `CommandRouter` in C# 12.",
    "requirements": [
        "Define `interface IOrderRule { decimal Adjust(OrderContext ctx, decimal currentTotal); }` and `interface IReceiptSink { void Write(string line); }`.",
        "Implement `BulkDiscountRule` (10% off when `TotalUnits >= 5`) and `VipRule` (additional 5% off when `IsVip` is true).",
        "Define `CommandRouter` using a `switch` expression with list patterns (`[\"add\", var sku, var qtyStr]`, `[\"vip\", \"on\" | \"off\"]`, `[\"checkout\"]`, `_`).",
        "Validate `int.TryParse` and positive quantity safely via `when` pattern guards.",
        "Inject a `ConsoleReceiptSink` (or buffered sink) into `PricingEngine` and verify checkout output.",
    ],
    "rubric": [("Cohesive interfaces & composition", 25), ("Property & list pattern matching", 30),
               ("Rule pipeline calculations", 25), ("Input validation & invalid command handling", 10),
               ("Clean output & zero warnings", 10)],
    "hints": ["Use `[\"add\", var sku, var q] when int.TryParse(q, out int qty) && qty > 0 => ...` inside the `switch` expression."],
    "solution": C("Command and rule engine reference solution", r"""
var sink = new BufferedSink();
var engine = new PricingEngine([new BulkDiscountRule(), new VipRule()], sink);
var router = new CommandRouter(engine);

string[] inputs =
[
    "add KB-1 2",
    "add MS-2 4",
    "add BAD -1",
    "vip on",
    "checkout",
    "unknown cmd"
];

foreach (string line in inputs)
{
    Console.WriteLine($"> {line} => {router.Execute(line.Split(' ', StringSplitOptions.RemoveEmptyEntries))}");
}
foreach (string r in sink.Lines) Console.WriteLine("SINK: " + r);

public record OrderContext(int TotalUnits, bool IsVip);
public interface IOrderRule { decimal Adjust(OrderContext ctx, decimal currentTotal); }
public interface IReceiptSink { void Write(string line); }

public sealed class BulkDiscountRule : IOrderRule
{
    public decimal Adjust(OrderContext ctx, decimal current)
        => ctx.TotalUnits >= 5 ? current * 0.90m : current;
}

public sealed class VipRule : IOrderRule
{
    public decimal Adjust(OrderContext ctx, decimal current)
        => ctx.IsVip ? current * 0.95m : current;
}

public sealed class BufferedSink : IReceiptSink
{
    public List<string> Lines { get; } = [];
    public void Write(string line) => Lines.Add(line);
}

public sealed class PricingEngine(IReadOnlyList<IOrderRule> rules, IReceiptSink sink)
{
    private readonly Dictionary<string, decimal> _prices = new() { ["KB-1"] = 50m, ["MS-2"] = 20m };
    private readonly List<(string Sku, int Qty)> _items = [];
    public bool IsVip { get; set; }

    public bool TryAdd(string sku, int qty)
    {
        if (!_prices.ContainsKey(sku) || qty <= 0) return false;
        _items.Add((sku, qty));
        return true;
    }

    public decimal Checkout()
    {
        decimal total = _items.Sum(i => _prices[i.Sku] * i.Qty);
        int units = _items.Sum(i => i.Qty);
        var ctx = new OrderContext(units, IsVip);
        foreach (var rule in rules) total = rule.Adjust(ctx, total);
        total = Math.Round(total, 2);
        sink.Write($"Units={units}, Vip={IsVip}, Final={total:F2}");
        return total;
    }
}

public sealed class CommandRouter(PricingEngine engine)
{
    public string Execute(string[] tokens) => tokens switch
    {
        ["add", var sku, var q] when int.TryParse(q, out int qty) && engine.TryAdd(sku, qty)
            => $"Added {qty} x {sku}",
        ["add", ..] => "Invalid add arguments",
        ["vip", "on"] => (engine.IsVip = true) ? "VIP enabled" : "",
        ["vip", "off"] => !(engine.IsVip = false) ? "VIP disabled" : "",
        ["checkout"] => $"Total = {engine.Checkout():F2}",
        _ => "Unknown command"
    };
}
""", output=r"""
> add KB-1 2 => Added 2 x KB-1
> add MS-2 4 => Added 4 x MS-2
> add BAD -1 => Invalid add arguments
> vip on => VIP enabled
> checkout => Total = 153.90
> unknown cmd => Unknown command
SINK: Units=6, Vip=True, Final=153.90
""", explain=r"""
- Combines list patterns (`["add", var sku, var q]`), `when` guards, and composable `IOrderRule` + `IReceiptSink` injection cleanly.
"""),
})

MODULE = M("Interfaces, Pattern Matching and Composition", "Interfaces, multiple contracts, dependency injection, pattern matching (property, relational, logical and list patterns).", [
    S("Concepts", "Interfaces, composition and pattern matching.", [L1, L2]),
    S("Practice", "Exercises on interfaces and patterns.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 10.", [QUIZ, ASSIGN]),
])
