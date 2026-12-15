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
