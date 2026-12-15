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

#### Example: Multiple interfaces and constructor dependency injection

```csharp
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
```

Expected output:

```text
[Card] Charged 49.90 for ORD-101
[Notify] Confirmed ORD-101
```

- `OrderProcessor` depends only on `IPaymentGateway` and `INotifier`, making it trivial to test with mock implementations.
