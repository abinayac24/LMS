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

#### Example: Solutions 2 & 3: DiscountRule polymorphism and arithmetic Expr AST

```csharp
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
```

Expected output:

```text
NoDiscount on 100 -> 100.00
FlatDiscount on 100 -> 85.00
PercentDiscount on 100 -> 80.00
(2 + 3) * 4 = 20
```

- Both hierarchies use `sealed` concrete classes overriding `abstract` base methods cleanly.
