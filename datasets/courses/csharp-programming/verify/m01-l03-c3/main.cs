Console.Write("What is your name? ");
string? name = Console.ReadLine();

Console.Write("Which city do you live in? ");
string? city = Console.ReadLine();

Console.WriteLine();
Console.WriteLine($"Nice to meet you, {name} from {city}!");
Console.WriteLine($"Your name has {name?.Length ?? 0} characters.");
