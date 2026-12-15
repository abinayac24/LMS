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
