if (args.Length == 0)
{
    Console.WriteLine("No arguments given.");
}
else
{
    Console.WriteLine($"Received {args.Length} argument(s):");
    for (int i = 0; i < args.Length; i++)
    {
        Console.WriteLine($"{i + 1}: {args[i]}");
    }
}
