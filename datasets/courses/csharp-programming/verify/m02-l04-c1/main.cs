using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

double celsius = 25;
double fahrenheit = celsius * 9 / 5 + 32;
double kelvin = celsius + 273.15;

Console.WriteLine($"{celsius:F2} C = {fahrenheit:F2} F");
Console.WriteLine($"{celsius:F2} C = {kelvin:F2} K");
