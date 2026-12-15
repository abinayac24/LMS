## Learning objectives

By the end of this lesson you will be able to:

- design `abstract` base classes with shared template logic and `abstract` extension hooks,
- override `ToString()`, `Equals(object?)`, and `GetHashCode()` consistently when custom class equality is needed,
- decide cleanly between an `abstract class` (shared state & partial implementation) and an `interface` (contract only).

## Abstract classes vs concrete bases

An `abstract class` cannot be instantiated directly with `new`. It can hold fields, constructors, concrete helper methods, `virtual` methods with defaults, and `abstract` methods (which have no body and *must* be overridden by concrete subclasses). This is ideal for the **Template Method** pattern: the base class defines a fixed `Execute()` workflow calling abstract `Validate()` and `RunCore()` steps implemented by each subclass.

## Overriding `ToString`, `Equals` and `GetHashCode`

Every C# type inherits `ToString()`, `Equals()`, and `GetHashCode()` from `System.Object`. While `record`s generate value equality automatically (Module 7), if you ever override `Equals` on a `class`, you **must** also override `GetHashCode()` using `HashCode.Combine(...)` — otherwise `Dictionary<TKey, V>` and `HashSet<T>` break silently (`CS0659` warning)!

## Real-world application and common mistakes

Document exporters (`CsvExporter`, `JsonExporter` inheriting `ReportExporter`), game entity loops, and workflow runners rely on `abstract` template base classes to keep validation, headers, and error wrapping uniform across subclasses while still letting each format customize its core body step. Similarly, custom composite cache keys like `TagKey` rely on matching `Equals` and `GetHashCode` contracts so lookups never miss due to case differences.

Common mistakes to watch carefully:
- Overriding `Equals(object?)` without overriding `GetHashCode()` triggers compiler warning `CS0659` and breaks `HashSet<T>` / `Dictionary<K, V>` whenever two "equal" objects hash into completely different buckets.
- Calling `virtual` methods inside a base-class constructor — the subclass constructor body has not executed yet, so subclass fields still read as `null` or zero!
- Rewriting `ToString`/`Equals` boilerplate on plain DTO classes instead of declaring a `sealed record`.

#### Example: Template Method abstract class and System.Object overrides

```csharp
ReportExporter csv = new CsvExporter();
Console.WriteLine(csv.Export(["Asha", "Bilal"]));

var k1 = new TagKey("NET", 8);
var k2 = new TagKey("net", 8);
Console.WriteLine($"TagKey equal? {k1.Equals(k2)}, set count: {new HashSet<TagKey> { k1, k2 }.Count}");

public abstract class ReportExporter
{
    public string Export(IEnumerable<string> rows)
        => $"{Header()}\n{FormatBody(rows)}";

    protected virtual string Header() => "--- REPORT ---";
    protected abstract string FormatBody(IEnumerable<string> rows);
}

public sealed class CsvExporter : ReportExporter
{
    protected override string Header() => "index,name";
    protected override string FormatBody(IEnumerable<string> rows)
        => string.Join('\n', rows.Select((r, i) => $"{i + 1},{r}"));
}

public sealed class TagKey(string code, int version)
{
    public string Code { get; } = code;
    public int Version { get; } = version;

    public override bool Equals(object? obj)
        => obj is TagKey other && Code.Equals(other.Code, StringComparison.OrdinalIgnoreCase) && Version == other.Version;

    public override int GetHashCode()
        => HashCode.Combine(Code.ToUpperInvariant(), Version);
}
```

Expected output:

```text
index,name
1,Asha
2,Bilal
TagKey equal? True, set count: 1
```

- `TagKey.GetHashCode()` hashes `Code.ToUpperInvariant()` so `k1` and `k2` produce identical hash codes inside `HashSet<TagKey>`.
