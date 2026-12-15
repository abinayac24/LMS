namespace FirstApp;

internal class Program
{
    private static void Main(string[] args)
    {
        Console.WriteLine("Hello from Main!");
        Console.WriteLine($"Arguments received: {args.Length}");
        foreach (string arg in args)
        {
            Console.WriteLine($"- {arg}");
        }
    }
}
