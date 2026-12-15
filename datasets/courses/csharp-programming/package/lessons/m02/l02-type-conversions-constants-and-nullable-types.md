## Learning objectives

By the end of this lesson you will be able to:

- distinguish implicit and explicit (cast) conversions,
- convert text to numbers with `Parse`, `TryParse` and `Convert`, and numbers to text with `ToString`,
- declare constants with `const`,
- use nullable value types and the operators `?.`, `??` and `??=`.

## Implicit conversions

When a conversion can never lose information, C# performs it automatically. An `int` always fits in a `long` or a
`double`, so these compile without any extra syntax:

```csharp
int small = 42;
long bigger = small;      // int -> long
double real = small;      // int -> double
```

The common implicit numeric conversions go "up" the chain `byte -> short -> int -> long -> float -> double`, and
from any integer type to `decimal`. There is **no** implicit conversion between `double` and `decimal`.

## Explicit conversions (casts)

When information might be lost, you must ask for the conversion with a **cast**, `(type)value`:

```csharp
double ratio = 7.9;
int whole = (int)ratio;   // 7: the fraction is discarded (truncated toward zero)
long big = 3_000_000_000;
int wrapped = (int)big;   // does not fit: the extra bits are dropped
```

A cast from floating point to integer **truncates**: `(int)7.9` is `7` and `(int)-7.9` is `-7`. A cast between
integer types that does not fit silently keeps only the low bits unless you use `checked` (next lesson).

## Rounding is different from casting

`Math.Round` rounds to the nearest value. By default .NET uses **banker's rounding** (`MidpointRounding.ToEven`):
a value exactly halfway rounds to the even neighbour, so `Math.Round(2.5)` is `2` and `Math.Round(3.5)` is `4`.
This avoids a bias when many values are rounded. Pass `MidpointRounding.AwayFromZero` for the "school" rule.
`Convert.ToInt32(double)` also rounds (with the same banker's rule), unlike a cast.

## Text to numbers: Parse and TryParse

Input from the keyboard, files and the web arrives as `string`. Each numeric type has:

| Method | On invalid text | Use when |
|---|---|---|
| `int.Parse(text)` | throws a `FormatException` | the text is guaranteed to be valid |
| `int.TryParse(text, out int value)` | returns `false`, `value` is 0 | the text comes from a user or a file |
| `Convert.ToInt32(text)` | throws; returns 0 for `null` | converting between many types generically |

`TryParse` is the safe default for user input. The `out int value` part declares a variable that the method fills
in (module 4 explains `out`).

### Culture

Number formats differ between countries: `3.5` in English is `3,5` in German or French. `double.Parse` uses the
**current culture** of the machine unless told otherwise. When the format is fixed (files, configuration, data
exchange) pass `CultureInfo.InvariantCulture` from `System.Globalization`:

```csharp
double d = double.Parse("3.5", CultureInfo.InvariantCulture);
```

The examples in this course set the invariant culture where it matters so that they print the same output on
every computer.

## Numbers to text

Every value has a `ToString()` method, and string interpolation calls it for you. A **format string** controls the
result, for example `price.ToString("F2")` or `$"{price:F2}"` (more in the next lesson).

## Constants

A `const` is a value fixed at compile time that can never change:

```csharp
const int MaxPlayers = 4;
const string AppName = "ScoreKeeper";
```

Constants must be initialised with a compile-time value (a literal or an expression of other constants). They make
code readable (`MaxPlayers` instead of a "magic number" 4) and safe (assigning to a constant is a compile error).
For values computed at run time, a `readonly` field is used instead (module 7).

## Nullable value types

A value type always holds a value: an `int` cannot be "nothing". Sometimes "no value" is meaningful (a stock level
that has not been counted yet, an optional age). Add `?` to get a **nullable value type**:

```csharp
int? stock = null;
```

| Member or operator | Meaning |
|---|---|
| `stock.HasValue` | `true` when a value is present |
| `stock.Value` | the value; throws if there is none |
| `stock ?? 0` | **null-coalescing**: the value, or `0` when null |
| `stock ??= 10` | assign `10` only if `stock` is currently null |
| `stock.GetValueOrDefault()` | the value or `0` |

## Nullable reference types

Reference types such as `string` can already be `null`. With `<Nullable>enable</Nullable>` (the default in new
projects) the compiler distinguishes `string` (should never be null) from `string?` (may be null) and **warns**
when you might dereference a null. The **null-conditional operator** `?.` reads a member only if the object is not
null: `name?.Length` is `null` when `name` is null, instead of crashing with a `NullReferenceException`.

#### Example: Implicit conversions, casts and rounding

```csharp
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
```

Expected output:

```text
widened   = 42
truncated = 7
negative  = -7
wrapped   = -1294967296
Math.Round(2.5) = 2
Math.Round(3.5) = 4
AwayFromZero    = 3
Convert.ToInt32(7.9) = 8
```

- `double widened = whole;` needs no cast because every `int` fits in a `double`.
- `(int)7.9` and `(int)-7.9` drop the fraction, giving `7` and `-7`.
- 3,000,000,000 is larger than `int.MaxValue`; the cast keeps the low 32 bits, which represent
  3,000,000,000 - 4,294,967,296 = -1,294,967,296. `unchecked` states that this is intended.
- `Math.Round` uses banker's rounding by default: 2.5 goes to the even number 2, 3.5 to 4.
- `Convert.ToInt32` rounds instead of truncating, so 7.9 becomes 8.

#### Example: Parsing user input safely with TryParse

```csharp
using System.Globalization;

string[] inputs = { "25", "abc", "3.5", "-7", "" };

foreach (string input in inputs)
{
    if (int.TryParse(input, out int value))
    {
        Console.WriteLine($"'{input}' -> {value} (doubled: {value * 2})");
    }
    else
    {
        Console.WriteLine($"'{input}' is not a whole number");
    }
}

double price = double.Parse("3.5", CultureInfo.InvariantCulture);
Console.WriteLine($"Parsed double: {price * 2}");

int parsed = int.Parse("123");
string back = parsed.ToString();
Console.WriteLine(back + "4");
Console.WriteLine(parsed + 4);
```

Expected output:

```text
'25' -> 25 (doubled: 50)
'abc' is not a whole number
'3.5' is not a whole number
'-7' -> -7 (doubled: -14)
'' is not a whole number
Parsed double: 7
1234
127
```

- `int.TryParse` returns `true` and fills `value` only for valid whole numbers; `"3.5"` and the empty string are
  rejected without an exception.
- `double.Parse` with `CultureInfo.InvariantCulture` always treats `.` as the decimal separator.
- `"123"` parsed to `123` and back to a string shows the difference between text and number: `back + "4"`
  joins text (`1234`) while `parsed + 4` adds (`127`).

#### Example: Constants and nullable types

```csharp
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
```

Expected output:

```text
Green Grocer, VAT rate 0.20
Stock known? False
Stock shown: 0
Stock known? True, value 12
Nickname: (none)
Length via ?.: []
Nickname now: Ace, length 3
```

- `const` values cannot be changed; `0.20m` keeps its two decimal places when printed.
- `int? stock = null;` is allowed only because of the `?`. `stock ?? 0` supplies a fallback.
- `nickname?.Length` evaluates to `null` because `nickname` is null; interpolating `null` prints nothing,
  so the brackets are empty.
- `nickname ??= "Ace"` assigns only because `nickname` was null.

## Common mistakes

- **Using `int.Parse` on user input.** A typo crashes the program; use `TryParse` and handle `false`.
- **Expecting a cast to round.** `(int)2.99` is `2`. Use `Math.Round` or `Convert.ToInt32` to round.
- **Being surprised by banker's rounding.** `Math.Round(2.5)` is `2`; pass `MidpointRounding.AwayFromZero` if
  the business rule says otherwise.
- **Reading `.Value` of an empty nullable** throws `InvalidOperationException`. Check `HasValue` or use `??`.
- **Ignoring nullable warnings** (CS8602 "Dereference of a possibly null reference"). They point at real
  potential crashes.
- **Parsing with the machine's culture** for data files: `"3.5"` may fail or become 35 on a computer set to German.

## Key points

- Implicit conversions never lose information; casts may truncate or wrap.
- Prefer `TryParse` for any text you do not control; specify `CultureInfo.InvariantCulture` for fixed formats.
- `T?` adds "no value" to a value type; `?.`, `??` and `??=` handle nulls concisely.
