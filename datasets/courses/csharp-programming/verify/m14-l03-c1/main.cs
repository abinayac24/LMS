var events = new[]
{
    new SkuHit("SKU-C", 30),
    new SkuHit("SKU-A", 10),
    new SkuHit("SKU-A", 99), // duplicate SKU ignored by DistinctBy
    new SkuHit("SKU-D", 40),
    new SkuHit("SKU-B", 20),
};

var orderedUnique = events.DistinctBy(e => e.Sku).OrderBy(e => e.Sku).ToList();
var page2 = orderedUnique.Skip(2).Take(2);
Console.WriteLine("Page 2: " + string.Join(", ", page2.Select(e => $"{e.Sku}={e.Score}")));

foreach (var (batch, idx) in orderedUnique.Chunk(2).Select((b, i) => (b, i + 1)))
    Console.WriteLine($"Batch {idx}: max={batch.Max(x => x.Score)}");

var emptyScores = Array.Empty<int>();
double safeAvg = emptyScores.Select(x => (double)x).DefaultIfEmpty(0).Average();
Console.WriteLine($"Safe empty average: {safeAvg:F1}");

public sealed record SkuHit(string Sku, int Score);
