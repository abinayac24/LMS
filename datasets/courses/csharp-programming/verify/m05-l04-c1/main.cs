int[] temperatures = { 12, 17, 9, 21, 15 };

int highest = temperatures[0];
int lowest = temperatures[0];
int sum = 0;
foreach (int t in temperatures)
{
    if (t > highest) highest = t;
    if (t < lowest) lowest = t;
    sum += t;
}
double average = (double)sum / temperatures.Length;

Console.WriteLine($"Highest: {highest}");
Console.WriteLine($"Lowest: {lowest}");
Console.WriteLine($"Average: {average:F1}");
