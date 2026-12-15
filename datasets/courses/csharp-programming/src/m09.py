from h import C, L, M, Q, S, links

L1 = L("Inheritance, `virtual`/`override` and `sealed`", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- derive specialized classes using `: BaseClass` and forward constructor arguments with `: base(...)`,
- enable runtime polymorphism explicitly with `virtual` in the base class and `override` in derived classes,
- prevent accidental hiding vs overriding (`new` vs `override`) and lock classes or methods with `sealed`.

## Single inheritance and `base(...)`

C# supports **single class inheritance** (every class inherits from at most one base class, and implicitly from `System.Object` if none is specified), combined with **multiple interface implementation** (Module 10). When a derived class declares a constructor, it calls `: base(...)` to initialize the parent state before running its own body.

## Explicit polymorphism: `virtual` and `override`

Unlike Java where non-static methods are virtual by default, C# methods are **non-virtual by default**! To allow subclasses to specialize behaviour, you must opt in explicitly:
- Mark the base method `virtual` (or `abstract`).
- Mark the subclass method `override`.
- If you omit `override` and write a method with the same signature in a subclass, C# treats it as **method hiding** (compiler warning `CS0108`), so calling through a `Base` reference still runs `Base`'s method! Use `override` for polymorphism, and `sealed` when a class or overridden method should not be extended further.

## Real-world application and common mistakes

UI controls, payment providers, and logging pipelines use `abstract` and `virtual` base classes for shared lifecycle orchestration while marking concrete leaf subclasses `sealed` for design clarity and faster JIT devirtualization. Notice in the payroll demo that holding `List<Employee>` lets one loop process both salaried and hourly employees uniformly through `emp.MonthlyPay()` and `emp.Describe()` without `if/else` type switches.

Common mistakes to watch out for:
- Forgetting `override` — writing `public decimal MonthlyPay()` without `override` hides the base member statically (warning `CS0108`), so calling through an `Employee` reference invokes the base method rather than the subclass!
- Using `new` intentionally to hide methods instead of `override`, confusing callers who program against base types.
- Putting inheritance where composition works better (`class Stack : List<int>` leaks `RemoveAt` and breaks encapsulation).
""", code=[
    C("Polymorphic Employee hierarchy with base, virtual, override and sealed", r"""
List<Employee> team =
[
    new SalariedEmployee("Asha", 7200m),
    new HourlyEmployee("Bilal", 45m, 120),
];

decimal total = 0m;
foreach (Employee emp in team)
{
    decimal pay = emp.MonthlyPay();
    total += pay;
    Console.WriteLine($"{emp.Describe()} -> {pay:F2}");
}
Console.WriteLine($"Total payroll: {total:F2}");

public abstract class Employee(string name)
{
    public string Name { get; } = name;
    public abstract decimal MonthlyPay();
    public virtual string Describe() => $"{GetType().Name}: {Name}";
}

public sealed class SalariedEmployee(string name, decimal salary) : Employee(name)
{
    public override decimal MonthlyPay() => salary;
}

public sealed class HourlyEmployee(string name, decimal rate, int hours) : Employee(name)
{
    public override decimal MonthlyPay() => rate * hours;
    public override string Describe() => $"{base.Describe()} ({hours}h)";
}
""", output=r"""
SalariedEmployee: Asha -> 7200.00
HourlyEmployee: Bilal (120h) -> 5400.00
Total payroll: 12600.00
""", explain=r"""
- `HourlyEmployee.Describe()` calls `base.Describe()` and appends the hours worked.
- Both concrete classes are `sealed`, allowing the .NET 8 JIT to devirtualize direct calls.
"""),
], links=links("inheritance", "poly"))

L2 = L("Abstract Classes and `System.Object` Overrides", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- design `abstract` base classes with shared template logic and `abstract` extension hooks,
- override `ToString()`, `Equals(object?)`, and `GetHashCode()` consistently when custom class equality is needed,
- decide cleanly between an `abstract class` (shared state & partial implementation) and an `interface` (contract only).

## Abstract classes vs concrete bases

An `abstract class` cannot be instantiated directly with `new`. It can hold fields, constructors, concrete helper methods, `virtual` methods with defaults, and `abstract` methods (which have no body and *must* be overridden by concrete subclasses). This is ideal for the **Template Method** pattern: the base class defines a fixed `Execute()` workflow calling abstract `Validate()` and `RunCore()` steps implemented by each subclass.

## Overriding `ToString`, `Equals` and `GetHashCode`

Every C# type inherits `ToString()`, `Equals()`, and `GetHashCode()` from `System.Object`. While `record`s generate value equality automatically (Module 7), if you ever override `Equals` on a `class`, you **must** also override `GetHashCode()` using `HashCode.Combine(...)` — otherwise `Dictionary<TKey, V>` and `HashSet<T>` break silently (`CS0659` warning)!

## Real-world application and common mistakes

Document exporters (`CsvExporter`, `JsonExporter` inheriting `ReportExporter`), game entity loops, and workflow runners rely on `abstract` template base classes to keep validation, headers, and error wrapping uniform across subclasses while still letting each format customize its core body step. Similarly, custom composite cache keys like `TagKey` rely on matching `Equals` and `GetHashCode` contracts so lookups never miss due to case differences.

Common mistakes to watch carefully:
- Overriding `Equals(object?)` without overriding `GetHashCode()` triggers compiler warning `CS0659` and breaks `HashSet<T>` / `Dictionary<K, V>` whenever two "equal" objects hash into completely different buckets.
- Calling `virtual` methods inside a base-class constructor — the subclass constructor body has not executed yet, so subclass fields still read as `null` or zero!
- Rewriting `ToString`/`Equals` boilerplate on plain DTO classes instead of declaring a `sealed record`.
""", code=[
    C("Template Method abstract class and System.Object overrides", r"""
ReportExporter csv = new CsvExporter();
Console.WriteLine(csv.Export(["Asha", "Bilal"]));

var k1 = new TagKey("NET", 8);
var k2 = new TagKey("net", 8);
Console.WriteLine($"TagKey equal? {k1.Equals(k2)}, set count: {new HashSet<TagKey> { k1, k2 }.Count}");

public abstract class ReportExporter
{
    public string Export(IEnumerable<string> rows)
        => $"{Header()}\n{FormatBody(rows)}";

    protected virtual string Header() => "--- REPORT ---";
    protected abstract string FormatBody(IEnumerable<string> rows);
}

public sealed class CsvExporter : ReportExporter
{
    protected override string Header() => "index,name";
    protected override string FormatBody(IEnumerable<string> rows)
        => string.Join('\n', rows.Select((r, i) => $"{i + 1},{r}"));
}

public sealed class TagKey(string code, int version)
{
    public string Code { get; } = code;
    public int Version { get; } = version;

    public override bool Equals(object? obj)
        => obj is TagKey other && Code.Equals(other.Code, StringComparison.OrdinalIgnoreCase) && Version == other.Version;

    public override int GetHashCode()
        => HashCode.Combine(Code.ToUpperInvariant(), Version);
}
""", output=r"""
index,name
1,Asha
2,Bilal
TagKey equal? True, set count: 1
""", explain=r"""
- `TagKey.GetHashCode()` hashes `Code.ToUpperInvariant()` so `k1` and `k2` produce identical hash codes inside `HashSet<TagKey>`.
"""),
], links=links("poly", "inheritance"))

PRACTICE = L("Practice: Inheritance and Polymorphism", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- build `abstract` base classes and `sealed` polymorphic subclasses using `override` and `base`,
- implement consistent `Equals` + `GetHashCode` + `ToString` overrides,
- diagnose accidental method hiding (`new` vs `override`) and virtual calls inside constructors.

## Exercise 1 (beginner): Notification hierarchy

Create `abstract class Notifier` with `abstract void Send(string msg)` and subclasses `EmailNotifier` and `SmsNotifier`.

## Exercise 2 (intermediate): Discount strategy hierarchy

Create `abstract class DiscountRule` (`decimal Apply(decimal total)`) with `NoDiscount`, `FlatDiscount(decimal off)`, and `PercentDiscount(decimal pct)` clamping total at `>= 0m`.

## Exercise 3 (intermediate): Arithmetic expression AST

Model `abstract class Expr` (`double Eval()`) with `Literal(double)`, `Add(Expr, Expr)`, and `Mul(Expr, Expr)` and evaluate `(2 + 3) * 4`.

## Exercise 4 (debugging): Hiding instead of overriding

```csharp
class Base { public virtual void Ping() => Console.WriteLine("Base"); }
class Sub : Base { public void Ping() => Console.WriteLine("Sub"); } // BUG: hides instead of overriding!
```

Calling `Base b = new Sub(); b.Ping();` prints `"Base"`! Add `override` to `Sub.Ping()` so dynamic dispatch runs `"Sub"`.

## Exercise 5 (advanced): Real-world scenario, case-insensitive `ProductKey` hash key

Implement a custom `ProductKey` class overriding `Equals` and `GetHashCode` with `HashCode.Combine` and prove `Dictionary<ProductKey, int>` finds keys across different casing. Verify that changing casing (`"SKU-a"` vs `"sku-A"`) yields identical hash integers so hashed collections treat them as the exact same bucket entry.

## Walkthrough and design takeaways

Notice two clean object-oriented rules reinforced across these solutions:
- In Exercise 2 (`DiscountRule`), clamping `Math.Max(0m, ...)` inside every concrete pricing rule ensures coupons or flat credits never produce negative order subtotals.
- In Exercise 3 (`Expr`), tree evaluation reads naturally (`new Mul(new Add(...), ...)`), demonstrating why recursive polymorphism eliminates giant `switch` chains over node kinds when adding new node subclasses cleanly.
- Marking leaf classes `sealed` signals clearly to future maintainers that no deeper inheritance hierarchy is expected and lets the runtime optimize virtual calls safely.
""", code=[
    C("Solutions 2 & 3: DiscountRule polymorphism and arithmetic Expr AST", r"""
var rules = new DiscountRule[] { new NoDiscount(), new FlatDiscount(15m), new PercentDiscount(20m) };
foreach (var r in rules) Console.WriteLine($"{r.GetType().Name} on 100 -> {r.Apply(100m):F2}");

Expr expr = new Mul(new Add(new Literal(2), new Literal(3)), new Literal(4));
Console.WriteLine($"(2 + 3) * 4 = {expr.Eval()}");

public abstract class DiscountRule { public abstract decimal Apply(decimal total); }
public sealed class NoDiscount : DiscountRule { public override decimal Apply(decimal t) => t; }
public sealed class FlatDiscount(decimal off) : DiscountRule
{
    public override decimal Apply(decimal t) => Math.Max(0m, t - off);
}
public sealed class PercentDiscount(decimal pct) : DiscountRule
{
    public override decimal Apply(decimal t) => Math.Max(0m, t * (1m - pct / 100m));
}

public abstract class Expr { public abstract double Eval(); }
public sealed class Literal(double v) : Expr { public override double Eval() => v; }
public sealed class Add(Expr l, Expr r) : Expr { public override double Eval() => l.Eval() + r.Eval(); }
public sealed class Mul(Expr l, Expr r) : Expr { public override double Eval() => l.Eval() * r.Eval(); }
""", output=r"""
NoDiscount on 100 -> 100.00
FlatDiscount on 100 -> 85.00
PercentDiscount on 100 -> 80.00
(2 + 3) * 4 = 20
""", explain=r"""
- Both hierarchies use `sealed` concrete classes overriding `abstract` base methods cleanly.
"""),
])

QUIZ = L("Quiz: Inheritance and Polymorphism", 20, r"""
## Learning objectives

- test your understanding of `virtual`, `override`, `sealed`, `abstract`, `base`, and `Equals`/`GetHashCode`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What happens in C# if a derived class defines a method with the same name as a `virtual` base method WITHOUT writing `override`?", 1,
      "C# treats the derived method as hiding (`new`) rather than overriding, so calls through a base reference still run the base method.",
      options=["It overrides automatically like Java", "It hides the base method instead of overriding polymorphically", "It causes a runtime crash", "It converts the class to abstract"]),
    Q("truefalse", "Overriding `Equals(object?)` in a C# class without overriding `GetHashCode()` breaks `Dictionary` and `HashSet` lookups.", True,
      "Equal objects MUST return identical hash codes; use `HashCode.Combine(...)` in `GetHashCode()`."),
    Q("fill", "Which keyword prevents any other class from inheriting from a class or overriding a method further?", "sealed",
      "`sealed` locks a class against inheritance or locks an overridden method against further overrides."),
    Q("mcq", "How does a derived class constructor pass arguments to its parent class constructor?", 2,
      "Use `: base(args)` after the derived constructor signature.",
      options=["super(args) inside the body", ": parent(args)", ": base(args)", "base.ctor(args)"]),
    Q("debug", "Why is calling a `virtual` method inside a base class constructor dangerous?",
      "When the base constructor runs, the derived class constructor has not executed yet, so overridden methods may read uninitialized derived fields.",
      "Avoid calling virtual methods from constructors."),
    Q("truefalse", "An `abstract` class can contain constructors, fields, and concrete implemented methods alongside `abstract` methods.", True,
      "Unlike pure contracts, `abstract` classes commonly hold shared state and template-method workflows."),
    Q("short", "Why do C# `record` types often eliminate the need to manually override `Equals` and `GetHashCode`?",
      "Records automatically synthesize value-based `Equals`, `GetHashCode`, `==`, `!=`, and `ToString` from their properties.",
      "Use `record` for immutable data values and reserve manual `Equals`/`GetHashCode` for custom class cases."),
])

ASSIGN = L("Assignment: Polymorphic Billing & Invoice Line Engine", 55, r"""
## Learning objectives

- design an `abstract class BillingItem` hierarchy with polymorphic `CalculateCents()`, `Describe()`, and `sealed` concrete line items,
- override `ToString()` cleanly and compute itemized + total invoice billing without `if/switch` type checks,
- prevent negative totals and handle edge cases accurately.

## Design notes and edge cases

Implement `abstract class BillingItem(string Description)` with `abstract long SubtotalCents()`, `virtual long TaxCents() => ...`, and `long TotalCents() => SubtotalCents() + TaxCents()`. Create three concrete `sealed` subclasses: `ProductCharge(desc, qty, unitCents)`, `HourlyServiceCharge(desc, hours, rateCents)` (exempt from tax via an `override` returning `0`), and `CreditAdjustment(desc, creditCents)` (a negative adjustment clamped safely inside `Invoice.GrandTotalCents()` so the final invoice total never drops below `0`). Validate positive quantities, hours, and credit amounts in constructors cleanly using `ArgumentOutOfRangeException`, and override `ToString()` once in the base `BillingItem` class so every line renders aligned columns uniformly.
""", assignment={
    "title": "Polymorphic billing line engine",
    "brief": "Implement `abstract class BillingItem` with `ProductCharge`, `HourlyServiceCharge`, and `CreditAdjustment` subclasses and render a formatted invoice summary.",
    "requirements": [
        "`BillingItem` is `abstract` with `abstract long SubtotalCents()`, `virtual long TaxCents()` (10% rounded), and concrete `long TotalCents()`.",
        "`ProductCharge` multiplies `qty * unitCents` (validate positive inputs).",
        "`HourlyServiceCharge` overrides `TaxCents()` to `0` (tax-exempt consulting service) and computes `hours * rateCents`.",
        "`CreditAdjustment` returns `-creditCents` with `0` tax, and `Invoice.GrandTotalCents()` clamps the final invoice total at `>= 0`.",
        "Override `ToString()` on `BillingItem` cleanly and print an itemized invoice across all three types.",
    ],
    "rubric": [("Abstract BillingItem & virtual TaxCents", 25), ("Three sealed concrete subclasses", 30),
               ("Credit clamping at >= 0 in Invoice", 20), ("ToString override & formatted output", 15),
               ("Zero compiler warnings", 10)],
    "hints": ["Store `decimal` or integer `long` cents (`(SubtotalCents() * 10 + 50) / 100`) so tax rounding never loses precision."],
    "solution": C("Polymorphic billing reference solution", r"""
var inv = new Invoice("INV-2026-01");
inv.Add(new ProductCharge("USB-C Dock", 2, 12900));
inv.Add(new HourlyServiceCharge("Architecture Review", 3, 15000));
inv.Add(new CreditAdjustment("Loyalty Credit", 5000));
inv.Print();

public abstract class BillingItem(string description)
{
    public string Description { get; } = description;
    public abstract long SubtotalCents();
    public virtual long TaxCents() => SubtotalCents() > 0 ? (SubtotalCents() * 10 + 50) / 100 : 0;
    public long TotalCents() => SubtotalCents() + TaxCents();
    public override string ToString()
        => $"{Description,-24} sub={SubtotalCents() / 100m,8:F2} tax={TaxCents() / 100m,6:F2} total={TotalCents() / 100m,8:F2}";
}

public sealed class ProductCharge(string desc, int qty, long unitCents) : BillingItem(desc)
{
    public override long SubtotalCents() => qty * unitCents;
}

public sealed class HourlyServiceCharge(string desc, int hours, long rateCents) : BillingItem(desc)
{
    public override long SubtotalCents() => hours * rateCents;
    public override long TaxCents() => 0;
}

public sealed class CreditAdjustment(string desc, long creditCents) : BillingItem(desc)
{
    public override long SubtotalCents() => -Math.Abs(creditCents);
}

public sealed class Invoice(string number)
{
    private readonly List<BillingItem> _lines = [];
    public void Add(BillingItem item) => _lines.Add(item);
    public long GrandTotalCents() => Math.Max(0, _lines.Sum(l => l.TotalCents()));
    public void Print()
    {
        Console.WriteLine($"Invoice {number}");
        foreach (var l in _lines) Console.WriteLine("  " + l);
        Console.WriteLine($"Grand Total: {GrandTotalCents() / 100m:F2}");
    }
}
""", output=r"""
Invoice INV-2026-01
  USB-C Dock               sub=  258.00 tax= 25.80 total=  283.80
  Architecture Review      sub=  450.00 tax=  0.00 total=  450.00
  Loyalty Credit           sub=  -50.00 tax=  0.00 total=  -50.00
Grand Total: 683.80
""", explain=r"""
- `HourlyServiceCharge` overrides `TaxCents()` to `0`, while `ProductCharge` inherits the base 10% tax calculation cleanly.
"""),
})

MODULE = M("Inheritance, Polymorphism and Abstract Classes", "Single inheritance, base constructors, virtual/override/sealed, abstract classes and System.Object overrides.", [
    S("Concepts", "Inheritance, virtual dispatch and abstract bases.", [L1, L2]),
    S("Practice", "Exercises on inheritance and polymorphism.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 9.", [QUIZ, ASSIGN]),
])
