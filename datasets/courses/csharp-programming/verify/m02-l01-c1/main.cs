int age = 30;
long population = 8_100_000_000L;
double temperature = 21.5;
decimal price = 19.99m;
bool isMember = true;
char grade = 'A';
string city = "Nairobi";
var count = 3;

Console.WriteLine($"age = {age}");
Console.WriteLine($"population = {population}");
Console.WriteLine($"temperature = {temperature}");
Console.WriteLine($"price = {price}");
Console.WriteLine($"isMember = {isMember}");
Console.WriteLine($"grade = {grade}");
Console.WriteLine($"city = {city}");
Console.WriteLine($"count is of type {count.GetType().Name}");
Console.WriteLine($"price is of type {price.GetType().Name}");
