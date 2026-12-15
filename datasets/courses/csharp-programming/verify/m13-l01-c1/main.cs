Func<decimal, decimal> addTax = p => p * 1.10m;
Func<decimal, decimal> round2 = p => Math.Round(p, 2);

var prices = new List<decimal> { 10m, 25.55m, 40m };
var finalPrices = TransformAll(prices, p => round2(addTax(p)));
Console.WriteLine("Taxed: " + string.Join(", ", finalPrices.Select(x => x.ToString("F2"))));

// Loop capture safe with loop-local copy
var actions = new List<Action>();
for (int i = 0; i < 3; i++)
{
    int captured = i;
    actions.Add(() => Console.Write($"{captured} "));
}
foreach (var act in actions) act();
Console.WriteLine();

static List<TOut> TransformAll<TIn, TOut>(IEnumerable<TIn> items, Func<TIn, TOut> map)
{
    var result = new List<TOut>();
    foreach (var item in items) result.Add(map(item));
    return result;
}
