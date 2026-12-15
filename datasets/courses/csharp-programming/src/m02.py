MODULE = {
    "title": "Variables, Data Types and Operators",
    "description": "Declaring variables, the built-in types, conversions, constants, nullable types, operators, overflow, the Math class and number formatting.",
    "sections": [
        {
            "title": "Concepts",
            "description": "How C# stores values and computes with them.",
            "lessons": [
                {
                    "title": "Variables and Built-in Types",
                    "minutes": 45,
                    "body": r'''## Learning objectives

By the end of this lesson you will be able to:

- declare and initialise variables with an explicit type or with `var`,
- choose a suitable built-in type (`int`, `long`, `double`, `decimal`, `bool`, `char`, `string`),
- explain the difference between value types and reference types,
- follow C# naming rules and conventions.

## What a variable is

A **variable** is a named storage location with a **type**. The type decides which values the variable can hold and
which operations are allowed on it. In C# the type is fixed when the variable is declared and never changes: an
`int` variable can never later hold a piece of text.

```csharp
int score;          // declaration: type then name
score = 10;         // assignment
int lives = 3;      // declaration with initialisation (the usual form)
score = score + 5;  // a variable can be given a new value of the same type
```

A local variable must be **definitely assigned** before it is read. The compiler refuses this:

```csharp
int total;
Console.WriteLine(total);   // error CS0165: Use of unassigned local variable 'total'
```

## Naming rules and conventions

| Rule or convention | Example |
|---|---|
| Names start with a letter or `_`, then letters, digits or `_` | `count`, `_cache`, `item2` |
| Names are case-sensitive | `total` and `Total` are different variables |
| Keywords cannot be names (unless prefixed with `@`) | `class` is invalid, `@class` is allowed but rare |
| Local variables and parameters use **camelCase** | `firstName`, `unitPrice` |
| Types, methods and properties use **PascalCase** | `Console`, `WriteLine`, `UnitPrice` |
| Constants use PascalCase | `MaxPlayers` |

Choose descriptive names: `daysUntilDeadline` tells the reader much more than `d`.

## The built-in types you will use most

| C# keyword | .NET type | Size | Typical use | Literal example |
|---|---|---|---|---|
| `int` | `System.Int32` | 4 bytes | whole numbers up to about 2.1 billion | `42`, `-7`, `1_000_000` |
| `long` | `System.Int64` | 8 bytes | very large whole numbers | `8_100_000_000L` |
| `double` | `System.Double` | 8 bytes | measurements, science, graphics | `3.14`, `1.5e-3` |
| `decimal` | `System.Decimal` | 16 bytes | money and exact decimal values | `19.99m` |
| `bool` | `System.Boolean` | 1 byte | yes/no conditions | `true`, `false` |
| `char` | `System.Char` | 2 bytes | a single UTF-16 character | `'A'`, `'\n'` |
| `string` | `System.String` | varies | text | `"Hello"` |

Other numeric types exist for special purposes: `byte` (0 to 255), `short`, `float` (a smaller, less precise
`double`, literal suffix `f`), and unsigned versions such as `uint` and `ulong`.

Each keyword is an alias for a .NET type: `int` and `System.Int32` are exactly the same thing. The `_` in numeric
literals is only a visual separator, like a thousands comma.

### double or decimal?

`double` stores numbers in **binary**, which cannot represent most decimal fractions exactly: `0.1 + 0.2` is not
exactly `0.3`. That is fine for physics, but not for money. `decimal` stores numbers in base 10 with up to 28-29
significant digits, so `0.1m + 0.2m` is exactly `0.3m`. Use `decimal` for prices, balances and anything a person
would add up on paper; use `double` for measurements and calculations where tiny rounding errors do not matter. A
decimal literal needs the `m` suffix: `decimal price = 19.99;` does not compile because `19.99` is a `double`.

## Implicitly typed variables: var

With `var` the compiler infers the type from the initial value:

```csharp
var count = 3;          // int
var name = "Ada";       // string
var ratio = 0.5;        // double
var price = 9.95m;      // decimal
```

`var` does **not** make a variable dynamic: `count` is an `int` forever. `var` needs an initialiser (`var x;` is
an error). Use `var` when the type is obvious from the right-hand side, and write the type out when it helps the
reader.

## Value types and reference types

C# types fall into two families:

- **Value types** (all the numeric types, `bool`, `char`, and structs) hold their data directly. Assigning one
  variable to another **copies the value**.
- **Reference types** (`string`, arrays, classes) hold a **reference** to an object stored elsewhere (on the
  heap). Assigning copies the reference, so two variables can refer to the same object.

`string` is a reference type, but it is **immutable**: no operation changes an existing string; operations such as
`+` create a new one. In practice strings therefore behave like values, as the third example shows. Module 7
returns to references when you build your own classes.

## Default values

Fields of classes and array elements start with a **default value**: `0` for numbers, `false` for `bool`,
`'\0'` for `char` and `null` for reference types. You can write `default` to get it explicitly:
`int zero = default;`. Local variables do not get default values; you must assign them.
''',
                    "code": [
                        {
                            "name": "Declaring variables of the built-in types",
                            "source": r'''int age = 30;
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
Console.WriteLine($"price is of type {price.GetType().Name}");''',
                            "output": r'''age = 30
population = 8100000000
temperature = 21.5
price = 19.99
isMember = True
grade = A
city = Nairobi
count is of type Int32
price is of type Decimal''',
                            "explain": r'''- Each line declares a variable with a type and an initial value; `L` marks a `long` literal and `m` a
  `decimal` literal.
- `var count = 3;` makes `count` an `int`, which `GetType().Name` confirms as `Int32` (the .NET name of `int`).
- `bool` values print as `True` and `False` with a capital letter.
- The digit separators `_` are not printed: they only exist in source code.''',
                        },
                        {
                            "name": "Ranges, sizes and double versus decimal",
                            "source": r'''Console.WriteLine($"int:  {int.MinValue} to {int.MaxValue}");
Console.WriteLine($"long: {long.MinValue} to {long.MaxValue}");
Console.WriteLine($"byte: {byte.MinValue} to {byte.MaxValue}");
Console.WriteLine($"Bytes: int {sizeof(int)}, long {sizeof(long)}, double {sizeof(double)}, decimal {sizeof(decimal)}");

double d = 0.1 + 0.2;
decimal m = 0.1m + 0.2m;
Console.WriteLine($"double:  0.1 + 0.2 = {d}");
Console.WriteLine($"decimal: 0.1 + 0.2 = {m}");
Console.WriteLine($"double equals 0.3?  {d == 0.3}");
Console.WriteLine($"decimal equals 0.3? {m == 0.3m}");''',
                            "output": r'''int:  -2147483648 to 2147483647
long: -9223372036854775808 to 9223372036854775807
byte: 0 to 255
Bytes: int 4, long 8, double 8, decimal 16
double:  0.1 + 0.2 = 0.30000000000000004
decimal: 0.1 + 0.2 = 0.3
double equals 0.3?  False
decimal equals 0.3? True''',
                            "explain": r'''- `MinValue` and `MaxValue` are constants defined on every numeric type.
- `sizeof` gives the size in bytes of a built-in value type.
- The `double` sum is the closest binary number to 0.3, which is slightly larger; .NET prints the shortest
  text that represents it exactly, so you see the error.
- The `decimal` sum is exactly `0.3`. This is why money is stored in `decimal`.''',
                        },
                        {
                            "name": "Copying values and working with char",
                            "source": r'''int a = 5;
int b = a;      // copies the value 5
b = 10;         // changes only b
Console.WriteLine($"a = {a}, b = {b}");

string first = "Hello";
string second = first;           // both refer to the same string object
second = second + " world";      // creates a NEW string; first is unchanged
Console.WriteLine($"first = {first}, second = {second}");

char letter = 'C';
Console.WriteLine($"{letter} has the code {(int)letter}");
Console.WriteLine($"The next letter is {(char)(letter + 1)}");
Console.WriteLine($"Is it a letter? {char.IsLetter(letter)}; a digit? {char.IsDigit(letter)}");

int notSet = default;
Console.WriteLine($"default(int) = {notSet}");''',
                            "output": r'''a = 5, b = 10
first = Hello, second = Hello world
C has the code 67
The next letter is D
Is it a letter? True; a digit? False
default(int) = 0''',
                            "explain": r'''- `int` is a value type: `b = a` copies the number, so changing `b` does not affect `a`.
- `string` is a reference type, but immutable: `second + " world"` builds a new string and `second` now refers
  to it, while `first` still refers to `"Hello"`.
- A `char` is stored as a number (its UTF-16 code). `(int)letter` shows it; `letter + 1` is an `int` (68) that
  `(char)` turns back into a character.
- `char.IsLetter` and `char.IsDigit` are helper methods of the `char` type.''',
                        },
                    ],
                    "after": r'''## Common mistakes

- **Using `double` for money.** Rounding errors accumulate; use `decimal` and the `m` suffix.
- **Forgetting the literal suffix:** `decimal price = 9.99;` (CS0664) and `float f = 1.5;` do not compile.
- **Reading an unassigned local variable** (CS0165). Initialise variables when you declare them.
- **Thinking `var` means "any type".** The type is inferred once and fixed.
- **Confusing `'A'` and `"A"`.** Single quotes make a `char`, double quotes a `string`.
- **Overflowing `int`** when counting large things such as bytes in a file or the world population: use `long`.

## Key points

- Every variable has a fixed type; `var` lets the compiler infer it.
- `int`, `long`, `double`, `decimal`, `bool`, `char` and `string` cover most everyday needs.
- Value types copy their data; reference types copy a reference. Strings are immutable.
''',
                    "links": [
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/built-in-types", "Built-in types (C# reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/floating-point-numeric-types", "Floating-point numeric types (C# reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/declarations", "Declaration statements and var (C# reference, Microsoft Learn)"),
                    ],
                },
                {
                    "title": "Type Conversions, Constants and Nullable Types",
                    "minutes": 45,
                    "body": r'''## Learning objectives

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
''',
                    "code": [
                        {
                            "name": "Implicit conversions, casts and rounding",
                            "source": r'''int whole = 42;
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
Console.WriteLine($"Convert.ToInt32(7.9) = {Convert.ToInt32(7.9)}");''',
                            "output": r'''widened   = 42
truncated = 7
negative  = -7
wrapped   = -1294967296
Math.Round(2.5) = 2
Math.Round(3.5) = 4
AwayFromZero    = 3
Convert.ToInt32(7.9) = 8''',
                            "explain": r'''- `double widened = whole;` needs no cast because every `int` fits in a `double`.
- `(int)7.9` and `(int)-7.9` drop the fraction, giving `7` and `-7`.
- 3,000,000,000 is larger than `int.MaxValue`; the cast keeps the low 32 bits, which represent
  3,000,000,000 - 4,294,967,296 = -1,294,967,296. `unchecked` states that this is intended.
- `Math.Round` uses banker's rounding by default: 2.5 goes to the even number 2, 3.5 to 4.
- `Convert.ToInt32` rounds instead of truncating, so 7.9 becomes 8.''',
                        },
                        {
                            "name": "Parsing user input safely with TryParse",
                            "source": r'''using System.Globalization;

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
Console.WriteLine(parsed + 4);''',
                            "output": r''''25' -> 25 (doubled: 50)
'abc' is not a whole number
'3.5' is not a whole number
'-7' -> -7 (doubled: -14)
'' is not a whole number
Parsed double: 7
1234
127''',
                            "explain": r'''- `int.TryParse` returns `true` and fills `value` only for valid whole numbers; `"3.5"` and the empty string are
  rejected without an exception.
- `double.Parse` with `CultureInfo.InvariantCulture` always treats `.` as the decimal separator.
- `"123"` parsed to `123` and back to a string shows the difference between text and number: `back + "4"`
  joins text (`1234`) while `parsed + 4` adds (`127`).''',
                        },
                        {
                            "name": "Constants and nullable types",
                            "source": r'''const string ShopName = "Green Grocer";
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
Console.WriteLine($"Nickname now: {nickname}, length {nickname.Length}");''',
                            "output": r'''Green Grocer, VAT rate 0.20
Stock known? False
Stock shown: 0
Stock known? True, value 12
Nickname: (none)
Length via ?.: []
Nickname now: Ace, length 3''',
                            "explain": r'''- `const` values cannot be changed; `0.20m` keeps its two decimal places when printed.
- `int? stock = null;` is allowed only because of the `?`. `stock ?? 0` supplies a fallback.
- `nickname?.Length` evaluates to `null` because `nickname` is null; interpolating `null` prints nothing,
  so the brackets are empty.
- `nickname ??= "Ace"` assigns only because `nickname` was null.''',
                        },
                    ],
                    "after": r'''## Common mistakes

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
''',
                    "links": [
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/types/casting-and-type-conversions", "Casting and type conversions (C# programming guide, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/nullable-value-types", "Nullable value types (C# reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/null-coalescing-operator", "The ?? and ??= operators (C# reference, Microsoft Learn)"),
                    ],
                },
                {
                    "title": "Operators, Expressions and the Math Class",
                    "minutes": 50,
                    "body": r'''## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, assignment, increment, comparison and logical operators,
- predict the result of integer division and the remainder operator,
- apply operator precedence and use parentheses to make intent clear,
- detect overflow with `checked`,
- use the `Math` class and format numbers with format strings such as `F2`, `N2` and `D5`.

## Arithmetic operators

| Operator | Meaning | `17 op 5` |
|---|---|---|
| `+` | addition | 22 |
| `-` | subtraction | 12 |
| `*` | multiplication | 85 |
| `/` | division | 3 (integer division!) |
| `%` | remainder | 2 |

When **both** operands are integers, `/` performs **integer division**: the result is truncated toward zero.
`17 / 5` is `3`, not `3.4`. If at least one operand is a `double` (or `decimal`), the division is fractional:
`17 / 5.0` or `(double)17 / 5` give `3.4`. Note that `(double)(17 / 5)` is still `3`: the integer division
happens first.

The remainder `%` has the sign of the left operand: `-17 % 5` is `-2`. A common use is testing divisibility:
`n % 2 == 0` means `n` is even.

Dividing an **integer** by zero throws `DivideByZeroException`. Dividing a **double** by zero does not throw: it
gives `∞`, `-∞` or `NaN` (not a number).

## Assignment and increment

| Operator | Same as |
|---|---|
| `x += 5` | `x = x + 5` |
| `x -= 5` | `x = x - 5` |
| `x *= 5` | `x = x * 5` |
| `x /= 5` | `x = x / 5` |
| `x %= 5` | `x = x % 5` |
| `x++` / `x--` | add / subtract 1 |

`x++` (postfix) produces the **old** value, then increments; `++x` (prefix) increments first and produces the
**new** value. On a line of its own the difference does not matter; inside a larger expression it does. Keep
increments on their own line for readability.

`+=` also works on strings: `message += "!";`.

## Comparison and logical operators

Comparison operators produce a `bool`: `==`, `!=`, `<`, `>`, `<=`, `>=`. Do not confuse `=` (assignment) with
`==` (equality test).

| Operator | Meaning | Short-circuit |
|---|---|---|
| `&&` | AND: true if both are true | the right side is skipped if the left is false |
| `\|\|` | OR: true if at least one is true | the right side is skipped if the left is true |
| `!` | NOT | - |
| `^` | XOR: true if exactly one is true | no |

**Short-circuit** evaluation lets you write safe checks such as `text != null && text.Length > 0`: when `text`
is null the second part is never evaluated.

## Precedence

Higher rows bind more tightly:

| Level | Operators |
|---|---|
| Primary | `x.y`, `f(x)`, `a[i]`, `x++`, `x--` |
| Unary | `+x`, `-x`, `!x`, `++x`, `--x`, `(T)x` |
| Multiplicative | `*`, `/`, `%` |
| Additive | `+`, `-` |
| Relational | `<`, `>`, `<=`, `>=` |
| Equality | `==`, `!=` |
| Logical AND | `&&` |
| Logical OR | `\|\|` |
| Null-coalescing | `??` |
| Conditional | `?:` |
| Assignment | `=`, `+=`, `??=` ... |

Operators of the same level are evaluated left to right (`10 - 4 - 3` is `3`), except assignment, which is right to
left. When in doubt, add parentheses: they cost nothing and make intent obvious.

## Overflow

Integer arithmetic is **unchecked** by default: `int.MaxValue + 1` silently wraps around to `int.MinValue`. Wrap
in `checked(...)` (or a `checked { }` block) to get an `OverflowException` instead. You can also turn on checking
for the whole project with `<CheckForOverflowUnderflow>true</CheckForOverflowUnderflow>` in the `.csproj` file.
`decimal` arithmetic always throws on overflow; `double` becomes infinity.

## The Math class

`System.Math` provides static methods and constants:

| Member | Example | Result |
|---|---|---|
| `Math.Sqrt(x)` | `Math.Sqrt(144)` | 12 |
| `Math.Pow(x, y)` | `Math.Pow(2, 10)` | 1024 |
| `Math.Abs(x)` | `Math.Abs(-7.5)` | 7.5 |
| `Math.Max(a, b)` / `Math.Min(a, b)` | `Math.Max(3, 9)` | 9 |
| `Math.Round(x, digits)` | `Math.Round(3.14159, 2)` | 3.14 |
| `Math.Floor(x)` / `Math.Ceiling(x)` | `Math.Floor(-2.5)` | -3 |
| `Math.Clamp(x, min, max)` | `Math.Clamp(120, 0, 100)` | 100 |
| `Math.PI`, `Math.E` | | 3.14159..., 2.71828... |

## Formatting numbers

Format strings go after a colon in interpolation (`$"{value:F2}"`) or into `ToString("F2")`:

| Format | Meaning | `1234.5` (invariant culture) |
|---|---|---|
| `F2` | fixed-point, 2 decimals | `1234.50` |
| `N2` | with group separators, 2 decimals | `1,234.50` |
| `F0` | no decimals (rounded to even) | `1234` |
| `E2` | scientific | `1.23E+003` |
| `D5` | integers only: at least 5 digits | `00042` for 42 |

An **alignment** comes before the colon: `{value,10:F2}` right-aligns in 10 characters, `{value,-10}` left-aligns.

Format strings follow the current culture's separators. Formats such as `C` (currency) also add a culture-specific
symbol, so their output differs between machines; for predictable output use `F2`/`N2` with an explicit culture.
''',
                    "code": [
                        {
                            "name": "Arithmetic, integer division and increments",
                            "source": r'''int a = 17, b = 5;
Console.WriteLine($"{a} + {b} = {a + b}");
Console.WriteLine($"{a} - {b} = {a - b}");
Console.WriteLine($"{a} * {b} = {a * b}");
Console.WriteLine($"{a} / {b} = {a / b}");
Console.WriteLine($"{a} % {b} = {a % b}");
Console.WriteLine($"(double){a} / {b} = {(double)a / b}");
Console.WriteLine($"(double)({a} / {b}) = {(double)(a / b)}");
Console.WriteLine($"-17 / 5 = {-17 / 5}, -17 % 5 = {-17 % 5}");

int x = 10;
x += 5;
x *= 2;
x -= 4;
x /= 3;
x %= 5;
Console.WriteLine($"x = {x}");

int i = 5;
Console.WriteLine(i++);
Console.WriteLine(i);
Console.WriteLine(++i);''',
                            "output": r'''17 + 5 = 22
17 - 5 = 12
17 * 5 = 85
17 / 5 = 3
17 % 5 = 2
(double)17 / 5 = 3.4
(double)(17 / 5) = 3
-17 / 5 = -3, -17 % 5 = -2
x = 3
5
6
7''',
                            "explain": r'''- Integer division drops the fraction; the cast must come **before** the division to get `3.4`.
- The remainder takes the sign of the left operand.
- `x` goes 10 -> 15 -> 30 -> 26 -> 8 (26 / 3, integer division) -> 3 (8 % 5).
- `i++` prints the old value 5 and then increments; `++i` increments 6 to 7 first and prints 7.''',
                        },
                        {
                            "name": "Comparison, logic, precedence and overflow",
                            "source": r'''int age = 20;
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
}''',
                            "output": r'''True
False
False
False
14
20
3
3345
Unchecked: -2147483648
Checked: overflow detected''',
                            "explain": r'''- `coupon != null && coupon.Length > 3` is safe: the left side is false, so `coupon.Length` is never evaluated.
- `*` binds more tightly than `+`; parentheses change the order.
- `1 + 2 + "3" + 4 + 5` is evaluated left to right: `1 + 2` is `3`, then `3 + "3"` is the string `"33"`, and
  from then on `+` joins text: `"334"`, `"3345"`.
- `max + 1` wraps silently to `int.MinValue`; inside `checked(...)` the same addition throws
  `OverflowException`, which the `try`/`catch` (module 10) handles.''',
                        },
                        {
                            "name": "The Math class and number formatting",
                            "source": r'''using System.Globalization;

// Use the invariant culture so the output is the same on every computer.
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

Console.WriteLine(Math.Sqrt(144));
Console.WriteLine(Math.Pow(2, 10));
Console.WriteLine(Math.Abs(-7.5));
Console.WriteLine(Math.Max(3, 9));
Console.WriteLine(Math.Round(3.14159, 2));
Console.WriteLine(Math.Floor(-2.5));
Console.WriteLine(Math.Ceiling(2.1));
Console.WriteLine(Math.Clamp(120, 0, 100));
Console.WriteLine(Math.PI.ToString("F4"));

double total = 1234.5;
Console.WriteLine($"F2: {total:F2}");
Console.WriteLine($"N2: {total:N2}");
Console.WriteLine($"F0: {total:F0}");
Console.WriteLine($"D5: {42:D5}");
Console.WriteLine($"[{42,6}] [{42,-6}] [{total,10:F1}]");''',
                            "output": r'''12
1024
7.5
9
3.14
-3
3
100
3.1416
F2: 1234.50
N2: 1,234.50
F0: 1234
D5: 00042
[    42] [42    ] [    1234.5]''',
                            "explain": r'''- `Math.Sqrt` and `Math.Pow` return `double`; whole results print without a decimal point.
- `Math.Floor(-2.5)` goes down to -3; `Math.Ceiling(2.1)` goes up to 3; `Math.Clamp` limits 120 to the range 0-100.
- `F2` always shows two decimals, `N2` adds thousands separators, `F0` rounds to a whole number.
- `{42,6}` right-aligns in 6 characters and `{42,-6}` left-aligns; `{total,10:F1}` combines alignment and format.
- Setting `CultureInfo.CurrentCulture` makes `.` and `,` predictable regardless of the computer's language.''',
                        },
                    ],
                    "after": r'''## Common mistakes

- **Integer division by accident:** `double average = sum / count;` with two `int`s loses the fraction. Cast one
  operand: `(double)sum / count`.
- **`=` instead of `==`** in a condition. With `int` the compiler rejects it (CS0029); with `bool` it silently
  assigns, so write `if (done)` rather than `if (done == true)`.
- **Using `&` and `|` instead of `&&` and `||`** for conditions: they do not short-circuit.
- **Relying on unchecked overflow.** Counters that can grow large should be `long`, or calculated in `checked`.
- **Mixing string concatenation and addition** without parentheses: `"Total: " + 2 + 3` prints `Total: 23`.
- **Comparing doubles with `==`** after calculations. Compare with a tolerance: `Math.Abs(a - b) < 1e-9`.

## Key points

- Integer `/` truncates; `%` gives the remainder with the sign of the left operand.
- `&&` and `||` short-circuit; use parentheses whenever precedence is not obvious.
- `checked` turns silent integer overflow into an exception.
- `Math` holds the common mathematical functions; `F2`, `N2`, `D5` and alignment control how numbers look.
''',
                    "links": [
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/", "C# operators and expressions (C# reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/arithmetic-operators", "Arithmetic operators (C# reference, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/standard/base-types/standard-numeric-format-strings", "Standard numeric format strings (.NET, Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/api/system.math", "Math class (.NET API reference, Microsoft Learn)"),
                    ],
                },
            ],
        },
        {
            "title": "Practice",
            "description": "Graded exercises on types, conversions and operators.",
            "lessons": [
                {
                    "title": "Hands-on Exercises: Variables, Types and Operators",
                    "minutes": 50,
                    "body": r'''## Learning objectives

- Choose appropriate types for real data.
- Convert between text and numbers safely.
- Write correct arithmetic, including integer division, remainders and rounding.

Try each exercise before reading its solution. Every solution sets the invariant culture so that numbers print the
same way everywhere.

## Exercise 1 (beginner): temperature converter

Store a temperature of 25 degrees Celsius in a `double` and print it in Fahrenheit (`F = C * 9 / 5 + 32`) and
Kelvin (`K = C + 273.15`), both with two decimals.

## Exercise 2 (intermediate): seconds to hours, minutes and seconds

Given `int totalSeconds = 7385;`, print `7385 s = 2 h 3 min 5 s` using only `/` and `%`.

## Exercise 3 (intermediate): safe input

Read a quantity from the input. If it is a valid whole number between 1 and 99, print the cost at 2.49 per item
(`decimal`), otherwise print `Invalid quantity`. The recorded run uses the input `12`.

## Exercise 4 (advanced): savings growth

A deposit of 1000.00 earns 4% interest per year, added at the end of each year. Print the balance after each of
three years with two decimals, then the total interest earned. Use `decimal` and a `for` loop (loops are covered
fully in module 3).

## Exercise 5 (debugging): the wrong average

This program should print `Average: 7.5`, but prints `Average: 7`. Explain why and fix it.

```csharp
int sum = 15;
int count = 2;
double average = sum / count;
Console.WriteLine($"Average: {average}");
```

## Exercise 6 (real-world scenario): electricity bill

A supplier charges a standing charge of 5.00 per month, 0.15 per kWh for the first 100 kWh and 0.20 per kWh above
that. A household used 345 kWh. Print the two energy charges, the standing charge and the total with two
decimals, using `decimal`, `const` for the tariff values and `Math.Min`/`Math.Max` to split the usage.
''',
                    "code": [
                        {
                            "name": "Solution 1: temperature converter",
                            "source": r'''using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

double celsius = 25;
double fahrenheit = celsius * 9 / 5 + 32;
double kelvin = celsius + 273.15;

Console.WriteLine($"{celsius:F2} C = {fahrenheit:F2} F");
Console.WriteLine($"{celsius:F2} C = {kelvin:F2} K");''',
                            "output": r'''25.00 C = 77.00 F
25.00 C = 298.15 K''',
                            "explain": "`celsius` is a `double`, so `celsius * 9 / 5` is computed in floating point (evaluated left to right: 225 / 5 = 45). Writing `9 / 5 * celsius` with integers would give `1 * celsius`, a classic bug.",
                        },
                        {
                            "name": "Solution 2: seconds to hours, minutes and seconds",
                            "source": r'''int totalSeconds = 7385;

int hours = totalSeconds / 3600;
int minutes = totalSeconds % 3600 / 60;
int seconds = totalSeconds % 60;

Console.WriteLine($"{totalSeconds} s = {hours} h {minutes} min {seconds} s");''',
                            "output": r'''7385 s = 2 h 3 min 5 s''',
                            "explain": r'''- 7385 / 3600 is 2 whole hours; 7385 % 3600 leaves 185 seconds.
- `%` and `/` have the same precedence and run left to right, so `totalSeconds % 3600 / 60` is `185 / 60` = 3.
- 7385 % 60 is 5 remaining seconds.''',
                        },
                        {
                            "name": "Solution 3: safe quantity input",
                            "source": r'''using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

const decimal UnitPrice = 2.49m;

Console.Write("Quantity: ");
string? text = Console.ReadLine();

if (int.TryParse(text, out int quantity) && quantity >= 1 && quantity <= 99)
{
    decimal cost = quantity * UnitPrice;
    Console.WriteLine();
    Console.WriteLine($"{quantity} x {UnitPrice:F2} = {cost:F2}");
}
else
{
    Console.WriteLine();
    Console.WriteLine("Invalid quantity");
}''',
                            "stdin": "12\n",
                            "output": r'''Quantity:
12 x 2.49 = 29.88''',
                            "explain": r'''- `TryParse` and the range checks are joined with `&&`; if parsing fails, the range checks are skipped.
- `quantity * UnitPrice` multiplies an `int` by a `decimal`; the `int` is converted implicitly to `decimal`.
- Try the inputs `0`, `100`, `abc` and an empty line: each prints `Invalid quantity`.''',
                        },
                        {
                            "name": "Solution 4: savings growth",
                            "source": r'''using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

const decimal Deposit = 1000.00m;
const decimal Rate = 0.04m;

decimal balance = Deposit;
for (int year = 1; year <= 3; year++)
{
    balance += balance * Rate;
    Console.WriteLine($"Year {year}: {balance,10:F2}");
}
Console.WriteLine($"Interest: {balance - Deposit,10:F2}");''',
                            "output": r'''Year 1:    1040.00
Year 2:    1081.60
Year 3:    1124.86
Interest:     124.86''',
                            "explain": r'''- `decimal` keeps the exact values 1040, 1081.6 and 1124.864; `F2` rounds only for display.
- `balance += balance * Rate` adds this year's interest to the balance (compound interest).
- `{balance,10:F2}` right-aligns in 10 characters so the columns line up.''',
                        },
                        {
                            "name": "Solution 5: the corrected average",
                            "source": r'''int sum = 15;
int count = 2;
double average = (double)sum / count;
Console.WriteLine($"Average: {average}");''',
                            "output": r'''Average: 7.5''',
                            "explain": "`sum / count` divides two `int`s, giving `7`, and only then is the result converted to `double`. Casting one operand before dividing makes the division fractional.",
                        },
                        {
                            "name": "Solution 6: electricity bill",
                            "source": r'''using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

const decimal StandingCharge = 5.00m;
const decimal LowRate = 0.15m;
const decimal HighRate = 0.20m;
const int LowBandKwh = 100;

int usedKwh = 345;

int lowKwh = Math.Min(usedKwh, LowBandKwh);
int highKwh = Math.Max(usedKwh - LowBandKwh, 0);

decimal lowCharge = lowKwh * LowRate;
decimal highCharge = highKwh * HighRate;
decimal total = lowCharge + highCharge + StandingCharge;

Console.WriteLine($"{lowKwh,4} kWh x {LowRate:F2} = {lowCharge,7:F2}");
Console.WriteLine($"{highKwh,4} kWh x {HighRate:F2} = {highCharge,7:F2}");
Console.WriteLine($"Standing charge      = {StandingCharge,7:F2}");
Console.WriteLine($"Total                = {total,7:F2}");''',
                            "output": r''' 100 kWh x 0.15 =   15.00
 245 kWh x 0.20 =   49.00
Standing charge      =    5.00
Total                =   69.00''',
                            "explain": r'''- `Math.Min` caps the low band at 100 kWh; `Math.Max(..., 0)` prevents a negative high band for small usage.
- All money values are `decimal` and all tariff values are `const`, so changing a tariff is a one-line edit.
- Check the result by hand: 100 x 0.15 = 15, 245 x 0.20 = 49, plus 5 = 69.''',
                        },
                    ],
                },
            ],
        },
        {
            "title": "Assessment",
            "description": "Knowledge check and assignment for module 2.",
            "lessons": [
                {
                    "title": "Knowledge Check: Variables, Types and Operators",
                    "minutes": 20,
                    "body": r'''## Learning objectives

- Check your understanding of types, conversions, nullable values and operators.

Answer every question, then compare with the answer key at the end.
''',
                    "quiz": [
                        {"type": "mcq", "q": "Which type should store a bank account balance?",
                         "options": ["float", "double", "decimal", "long"], "answer": 2,
                         "explain": "`decimal` stores decimal fractions exactly, which is what money needs. `double` and `float` introduce binary rounding errors; `long` cannot hold cents unless you scale manually."},
                        {"type": "output", "q": "What does this print?", "code": 'Console.WriteLine(7 / 2);\nConsole.WriteLine(7 % 2);\nConsole.WriteLine(7 / 2.0);',
                         "answer": "3, then 1, then 3.5 (one per line)",
                         "explain": "Two ints give integer division (3) and remainder (1); with a double operand the division is fractional."},
                        {"type": "truefalse", "q": "`var x = 5;` declares a variable that can later hold a string.", "answer": False,
                         "explain": "`var` infers the type `int` once; the variable stays an `int`."},
                        {"type": "mcq", "q": "What is the value of `(int)-3.8`?", "options": ["-4", "-3", "3", "-3.8"], "answer": 1,
                         "explain": "A cast truncates toward zero, so the fraction is simply discarded."},
                        {"type": "fill", "q": "To give a nullable `int? n` a value of 0 when it is null, write `int value = n ___ 0;`.",
                         "answer": "??", "explain": "The null-coalescing operator returns its left operand unless it is null."},
                        {"type": "multi", "q": "Which lines compile?",
                         "options": ["decimal p = 9.99;", "long big = 5;", "int i = 3.0;", "double d = 10;"], "answer": [1, 3],
                         "explain": "int to long and int to double are implicit. 9.99 is a double and needs the m suffix for decimal; 3.0 is a double and needs a cast to int."},
                        {"type": "output", "q": "What does this print?", "code": 'Console.WriteLine("Sum: " + 2 + 3);\nConsole.WriteLine(2 + 3 + " is the sum");',
                         "answer": "Sum: 23, then 5 is the sum",
                         "explain": "Left to right: in the first line text + 2 gives text, then + 3 appends. In the second, 2 + 3 is computed as numbers first."},
                        {"type": "debug", "q": "The input is \"abc\". What goes wrong and how do you fix it?", "code": 'string? text = Console.ReadLine();\nint age = int.Parse(text);',
                         "answer": "int.Parse throws a FormatException for invalid text. Use `if (int.TryParse(text, out int age)) ... else ...`.",
                         "explain": "TryParse reports failure through its bool result instead of an exception, which suits user input."},
                        {"type": "mcq", "q": "What does `Math.Round(4.5)` return?", "options": ["4", "5", "4.5", "It throws"], "answer": 0,
                         "explain": "The default is banker's rounding (to even): 4.5 rounds to 4."},
                        {"type": "short", "q": "Explain the difference between `i++` and `++i` when used inside an expression.",
                         "answer": "`i++` yields the old value and then increments; `++i` increments first and yields the new value.",
                         "explain": "Both add 1 to i; only the value of the expression differs."},
                    ],
                },
                {
                    "title": "Assignment: Shopping Bill Calculator",
                    "minutes": 75,
                    "body": r'''## Learning objectives

- Combine input, parsing, `decimal` arithmetic, constants, rounding and aligned formatting in one program.

The program reads its data from standard input, as a till would receive it from a scanner. Run it with
`dotnet run < items.txt`, or type the nine lines by hand.
''',
                    "assignment": {
                        "title": "Shopping Bill Calculator",
                        "brief": "A small shop needs a bill for three items. For each item the input gives the name, the unit price and the quantity on separate lines. Print an aligned bill with a 10% discount when the subtotal is above 50.00 and 20% VAT on the discounted amount.",
                        "requirements": [
                            "Read three items (name, price, quantity) with `Console.ReadLine()`; parse prices as `decimal` with `CultureInfo.InvariantCulture` and quantities with `int.Parse`.",
                            "Use `const` for the discount rate (0.10), the discount threshold (50) and the VAT rate (0.20).",
                            "Print a header `Item / Qty / Price / Line` and one line per item: name left-aligned in 10 characters, quantity right-aligned in 5, price and line total right-aligned in 10 with 2 decimals.",
                            "Print separators of 35 dashes before and after the items.",
                            "Round the discount and the VAT to cents with `MidpointRounding.AwayFromZero`.",
                            "Print Subtotal, Discount (as a negative amount), After discount, VAT and TOTAL, label left-aligned in 25 characters and amount right-aligned in 10 with 2 decimals.",
                            "Set the invariant culture so the output is identical on every machine.",
                        ],
                        "rubric": [("Correct input reading and parsing (decimal, invariant culture)", 20),
                                   ("Correct calculations: line totals, subtotal, discount rule, VAT, total", 30),
                                   ("Rounding to cents with AwayFromZero", 10),
                                   ("Output layout exactly as specified", 20),
                                   ("Constants instead of magic numbers, meaningful names", 10),
                                   ("Code readability and comments", 10)],
                        "hints": [
                            "`decimal.Parse(Console.ReadLine() ?? \"0\", CultureInfo.InvariantCulture)` parses a price.",
                            "`Math.Round(value, 2, MidpointRounding.AwayFromZero)` rounds to cents.",
                            "A `for` loop running three times avoids writing the reading code three times.",
                            "Check by hand: 14.00 + 12.00 + 34.99 = 60.99, so the discount applies.",
                        ],
                        "solution": {
                            "name": "Shopping bill calculator",
                            "source": r'''using System.Globalization;

CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
CultureInfo inv = CultureInfo.InvariantCulture;

const decimal DiscountRate = 0.10m;
const decimal DiscountThreshold = 50m;
const decimal VatRate = 0.20m;
string separator = new string('-', 35);

Console.WriteLine($"{"Item",-10}{"Qty",5}{"Price",10}{"Line",10}");
Console.WriteLine(separator);

decimal subtotal = 0m;
for (int i = 0; i < 3; i++)
{
    string name = Console.ReadLine() ?? "";
    decimal price = decimal.Parse(Console.ReadLine() ?? "0", inv);
    int quantity = int.Parse(Console.ReadLine() ?? "0");

    decimal lineTotal = price * quantity;
    subtotal += lineTotal;
    Console.WriteLine($"{name,-10}{quantity,5}{price,10:F2}{lineTotal,10:F2}");
}
Console.WriteLine(separator);

// The discount applies only above the threshold.
decimal discount = subtotal > DiscountThreshold
    ? Math.Round(subtotal * DiscountRate, 2, MidpointRounding.AwayFromZero)
    : 0m;
decimal afterDiscount = subtotal - discount;
decimal vat = Math.Round(afterDiscount * VatRate, 2, MidpointRounding.AwayFromZero);
decimal total = afterDiscount + vat;

Console.WriteLine($"{"Subtotal",-25}{subtotal,10:F2}");
Console.WriteLine($"{"Discount (10%)",-25}{-discount,10:F2}");
Console.WriteLine($"{"After discount",-25}{afterDiscount,10:F2}");
Console.WriteLine($"{"VAT (20%)",-25}{vat,10:F2}");
Console.WriteLine($"{"TOTAL",-25}{total,10:F2}");''',
                            "stdin": "Notebook\n3.50\n4\nPen\n1.20\n10\nBackpack\n34.99\n1\n",
                            "output": r'''Item        Qty     Price      Line
-----------------------------------
Notebook      4      3.50     14.00
Pen          10      1.20     12.00
Backpack      1     34.99     34.99
-----------------------------------
Subtotal                      60.99
Discount (10%)                -6.10
After discount                54.89
VAT (20%)                     10.98
TOTAL                         65.87''',
                            "explain": r'''- The loop reads three lines per item and keeps a running `subtotal`.
- 60.99 > 50, so the discount is 6.099 rounded to 6.10; 54.89 x 0.20 = 10.978 rounds to 10.98.
- Rounding each step to cents means the printed lines add up exactly: 54.89 + 10.98 = 65.87.
- The conditional operator `? :` (module 3) chooses between the discount and zero.''',
                        },
                    },
                },
            ],
        },
    ],
}
