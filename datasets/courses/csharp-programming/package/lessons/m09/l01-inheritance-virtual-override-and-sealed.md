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

#### Example: Polymorphic Employee hierarchy with base, virtual, override and sealed

```csharp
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
```

Expected output:

```text
SalariedEmployee: Asha -> 7200.00
HourlyEmployee: Bilal (120h) -> 5400.00
Total payroll: 12600.00
```

- `HourlyEmployee.Describe()` calls `base.Describe()` and appends the hours worked.
- Both concrete classes are `sealed`, allowing the .NET 8 JIT to devirtualize direct calls.
