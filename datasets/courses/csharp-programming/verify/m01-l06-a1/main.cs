// Reads three answers and prints them as a framed card.
Console.Write("Name: ");
string name = Console.ReadLine() ?? "";
Console.Write("City: ");
string city = Console.ReadLine() ?? "";
Console.Write("Goal: ");
string goal = Console.ReadLine() ?? "";

string border = new string('*', 37);

Console.WriteLine();
Console.WriteLine(border);
Console.WriteLine($"* {"Name:",-6} {name,-26} *");
Console.WriteLine($"* {"City:",-6} {city,-26} *");
Console.WriteLine($"* {"Goal:",-6} {goal,-26} *");
Console.WriteLine(border);
