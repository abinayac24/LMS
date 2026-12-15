int a = 17, b = 5;
Console.WriteLine($"{a} + {b} = {a + b}");
Console.WriteLine($"{a} - {b} = {a - b}");
Console.WriteLine($"{a} * {b} = {a * b}");
Console.WriteLine($"{a} / {b} = {a / b}");
Console.WriteLine($"{a} % {b} = {a % b}");
Console.WriteLine($"(double){a} / {b} = {(double)a / b}");
Console.WriteLine($"(double)({a} / {b}) = {(double)(a / b)}");
Console.WriteLine($"-17 / 5 = {-17 / 5}, -17 % 5 = {-17 % 5}");

int x = 10;
x += 5;
x *= 2;
x -= 4;
x /= 3;
x %= 5;
Console.WriteLine($"x = {x}");

int i = 5;
Console.WriteLine(i++);
Console.WriteLine(i);
Console.WriteLine(++i);
