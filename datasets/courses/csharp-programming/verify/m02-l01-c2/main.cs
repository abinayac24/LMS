Console.WriteLine($"int:  {int.MinValue} to {int.MaxValue}");
Console.WriteLine($"long: {long.MinValue} to {long.MaxValue}");
Console.WriteLine($"byte: {byte.MinValue} to {byte.MaxValue}");
Console.WriteLine($"Bytes: int {sizeof(int)}, long {sizeof(long)}, double {sizeof(double)}, decimal {sizeof(decimal)}");

double d = 0.1 + 0.2;
decimal m = 0.1m + 0.2m;
Console.WriteLine($"double:  0.1 + 0.2 = {d}");
Console.WriteLine($"decimal: 0.1 + 0.2 = {m}");
Console.WriteLine($"double equals 0.3?  {d == 0.3}");
Console.WriteLine($"decimal equals 0.3? {m == 0.3m}");
