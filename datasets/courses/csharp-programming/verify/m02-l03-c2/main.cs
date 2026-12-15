int age = 20;
bool hasTicket = true;
string? coupon = null;

Console.WriteLine(age >= 18 && hasTicket);
Console.WriteLine(age < 13 || age > 65);
Console.WriteLine(!hasTicket);
Console.WriteLine(coupon != null && coupon.Length > 3);

Console.WriteLine(2 + 3 * 4);
Console.WriteLine((2 + 3) * 4);
Console.WriteLine(10 - 4 - 3);
Console.WriteLine(1 + 2 + "3" + 4 + 5);

int max = int.MaxValue;
int wrapped = max + 1;
Console.WriteLine($"Unchecked: {wrapped}");
try
{
    int result = checked(max + 1);
    Console.WriteLine(result);
}
catch (OverflowException)
{
    Console.WriteLine("Checked: overflow detected");
}
