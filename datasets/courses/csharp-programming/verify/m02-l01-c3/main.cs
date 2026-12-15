int a = 5;
int b = a;      // copies the value 5
b = 10;         // changes only b
Console.WriteLine($"a = {a}, b = {b}");

string first = "Hello";
string second = first;           // both refer to the same string object
second = second + " world";      // creates a NEW string; first is unchanged
Console.WriteLine($"first = {first}, second = {second}");

char letter = 'C';
Console.WriteLine($"{letter} has the code {(int)letter}");
Console.WriteLine($"The next letter is {(char)(letter + 1)}");
Console.WriteLine($"Is it a letter? {char.IsLetter(letter)}; a digit? {char.IsDigit(letter)}");

int notSet = default;
Console.WriteLine($"default(int) = {notSet}");
