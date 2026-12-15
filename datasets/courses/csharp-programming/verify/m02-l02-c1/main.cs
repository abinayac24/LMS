int whole = 42;
double widened = whole;               // implicit int -> double
double ratio = 7.9;
int truncated = (int)ratio;           // explicit: fraction discarded
int negative = (int)-7.9;             // truncation goes toward zero
long big = 3_000_000_000;
int wrapped = unchecked((int)big);    // does not fit in an int

Console.WriteLine($"widened   = {widened}");
Console.WriteLine($"truncated = {truncated}");
Console.WriteLine($"negative  = {negative}");
Console.WriteLine($"wrapped   = {wrapped}");

Console.WriteLine($"Math.Round(2.5) = {Math.Round(2.5)}");
Console.WriteLine($"Math.Round(3.5) = {Math.Round(3.5)}");
Console.WriteLine($"AwayFromZero    = {Math.Round(2.5, MidpointRounding.AwayFromZero)}");
Console.WriteLine($"Convert.ToInt32(7.9) = {Convert.ToInt32(7.9)}");
