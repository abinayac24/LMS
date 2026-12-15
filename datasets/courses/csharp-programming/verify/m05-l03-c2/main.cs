var orders = new Queue<string>();
orders.Enqueue("Order 1: latte");
orders.Enqueue("Order 2: espresso");
orders.Enqueue("Order 3: tea");

Console.WriteLine($"Waiting: {orders.Count}, next: {orders.Peek()}");
while (orders.Count > 0)
{
    Console.WriteLine($"Serving {orders.Dequeue()}");
}
if (!orders.TryDequeue(out string? nextOrder))
{
    Console.WriteLine("No more orders.");
}

var history = new Stack<string>();
history.Push("home");
history.Push("products");
history.Push("product/42");
Console.WriteLine($"Current page: {history.Peek()}");

string left = history.Pop();
Console.WriteLine($"Back pressed: left {left}, now on {history.Peek()}");

history.Push("cart");
Console.WriteLine("History, newest first: " + string.Join(" <- ", history));
