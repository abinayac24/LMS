const string ShopName = "Green Grocer";
const decimal VatRate = 0.20m;

int? stock = null;
Console.WriteLine($"{ShopName}, VAT rate {VatRate}");
Console.WriteLine($"Stock known? {stock.HasValue}");
Console.WriteLine($"Stock shown: {stock ?? 0}");

stock = 12;
Console.WriteLine($"Stock known? {stock.HasValue}, value {stock.Value}");

string? nickname = null;
Console.WriteLine($"Nickname: {nickname ?? "(none)"}");
Console.WriteLine($"Length via ?.: [{nickname?.Length}]");

nickname ??= "Ace";
Console.WriteLine($"Nickname now: {nickname}, length {nickname.Length}");
