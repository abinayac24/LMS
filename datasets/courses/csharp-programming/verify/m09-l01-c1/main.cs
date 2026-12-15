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
