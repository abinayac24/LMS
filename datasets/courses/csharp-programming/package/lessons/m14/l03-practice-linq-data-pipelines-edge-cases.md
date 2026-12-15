## Learning objectives

By the end of this lesson you will be able to:

- paginate and deduplicate collections cleanly using `Skip`, `Take`, `DistinctBy`, and `Chunk`,
- avoid null-collection and empty-sequence exceptions in aggregation pipelines,
- choose between `FirstOrDefault`, `SingleOrDefault`, `DefaultIfEmpty`, and `Aggregate`.

## Guided exercises

Before running your code, predict what each pipeline prints when empty sequences or duplicate keys appear:
1. **Safe pagination & `DistinctBy`**: Given product logs with duplicate SKUs, keep only the first record per SKU using `.DistinctBy(p => p.Sku)`, sort alphabetically, and display page 2 (`Skip(2).Take(2)`). Notice why ordering *after* `DistinctBy` (or *before*, if newest timestamp wins!) changes which record survives when duplicates share the same SKU key.
2. **Batching with `Chunk` and empty-sequence safety**: Split a sequence of task durations into batches of 2 using `.Chunk(2)`, report each batch's maximum duration, and use `.DefaultIfEmpty(0)` before `.Average()` so empty collections return `0.0` rather than crashing at runtime.
3. **Single-pass vs multi-pass cost**: Notice why materializing `.ToList()` after `OrderBy` avoids re-sorting the deduplicated stream when computing `Skip/Take` pages and `Chunk` batches sequentially.

## Key statement breakdown

- `events.DistinctBy(e => e.Sku)` hashes seen keys lazily without requiring a custom `IEqualityComparer<SkuHit>`.
- `orderedUnique.Skip(2).Take(2)` builds page 2 of size 2; in production APIs validate `page >= 1` and clamp `pageSize` so negative offsets never leak unexpected records.
- `emptyScores.Select(x => (double)x).DefaultIfEmpty(0).Average()` yields one fallback `0.0` element when the input array has zero items, guaranteeing safe numeric aggregation without branching.

## Real-world application and common mistakes

Pagination helpers, CSV importers that deduplicate incoming rows by email or SKU, and batch uploaders (`Chunk(100)`) rely heavily on .NET 6+ LINQ operators like `DistinctBy` and `Chunk`. Calling `.Average()`, `.Min()`, `.Max()`, or `.First()` on an empty sequence throws `InvalidOperationException` — guard empty groups, validate page boundaries defensively, and use `.DefaultIfEmpty(...)` or `.FirstOrDefault()` whenever zero-match queries are legitimate domain outcomes.

#### Example: DistinctBy, Skip/Take pagination, Chunk and DefaultIfEmpty

```csharp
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
```

Expected output:

```text
Page 2: SKU-C=30, SKU-D=40
Batch 1: max=20
Batch 2: max=40
Safe empty average: 0.0
```

- `DistinctBy(e => e.Sku)` preserves the first item encountered per unique `Sku`.
- `DefaultIfEmpty(0)` prevents `Average()` from throwing on an empty array.
