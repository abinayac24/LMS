## Learning objectives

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

#### Example: Arithmetic, integer division and increments

```csharp
int a = 17, b = 5;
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
Console.WriteLine(++i);
```

Expected output:

```text
17 + 5 = 22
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
7
```

- Integer division drops the fraction; the cast must come **before** the division to get `3.4`.
- The remainder takes the sign of the left operand.
- `x` goes 10 -> 15 -> 30 -> 26 -> 8 (26 / 3, integer division) -> 3 (8 % 5).
- `i++` prints the old value 5 and then increments; `++i` increments 6 to 7 first and prints 7.

#### Example: Comparison, logic, precedence and overflow

```csharp
int age = 20;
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
}
```

Expected output:

```text
True
False
False
False
14
20
3
3345
Unchecked: -2147483648
Checked: overflow detected
```

- `coupon != null && coupon.Length > 3` is safe: the left side is false, so `coupon.Length` is never evaluated.
- `*` binds more tightly than `+`; parentheses change the order.
- `1 + 2 + "3" + 4 + 5` is evaluated left to right: `1 + 2` is `3`, then `3 + "3"` is the string `"33"`, and
  from then on `+` joins text: `"334"`, `"3345"`.
- `max + 1` wraps silently to `int.MinValue`; inside `checked(...)` the same addition throws
  `OverflowException`, which the `try`/`catch` (module 10) handles.

#### Example: The Math class and number formatting

```csharp
using System.Globalization;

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
Console.WriteLine($"[{42,6}] [{42,-6}] [{total,10:F1}]");
```

Expected output:

```text
12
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
[    42] [42    ] [    1234.5]
```

- `Math.Sqrt` and `Math.Pow` return `double`; whole results print without a decimal point.
- `Math.Floor(-2.5)` goes down to -3; `Math.Ceiling(2.1)` goes up to 3; `Math.Clamp` limits 120 to the range 0-100.
- `F2` always shows two decimals, `N2` adds thousands separators, `F0` rounds to a whole number.
- `{42,6}` right-aligns in 6 characters and `{42,-6}` left-aligns; `{total,10:F1}` combines alignment and format.
- Setting `CultureInfo.CurrentCulture` makes `.` and `,` predictable regardless of the computer's language.

## Common mistakes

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
