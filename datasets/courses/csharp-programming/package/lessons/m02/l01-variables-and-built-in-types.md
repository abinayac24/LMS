## Learning objectives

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

#### Example: Declaring variables of the built-in types

```csharp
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
```

Expected output:

```text
age = 30
population = 8100000000
temperature = 21.5
price = 19.99
isMember = True
grade = A
city = Nairobi
count is of type Int32
price is of type Decimal
```

- Each line declares a variable with a type and an initial value; `L` marks a `long` literal and `m` a
  `decimal` literal.
- `var count = 3;` makes `count` an `int`, which `GetType().Name` confirms as `Int32` (the .NET name of `int`).
- `bool` values print as `True` and `False` with a capital letter.
- The digit separators `_` are not printed: they only exist in source code.

#### Example: Ranges, sizes and double versus decimal

```csharp
Console.WriteLine($"int:  {int.MinValue} to {int.MaxValue}");
Console.WriteLine($"long: {long.MinValue} to {long.MaxValue}");
Console.WriteLine($"byte: {byte.MinValue} to {byte.MaxValue}");
Console.WriteLine($"Bytes: int {sizeof(int)}, long {sizeof(long)}, double {sizeof(double)}, decimal {sizeof(decimal)}");

double d = 0.1 + 0.2;
decimal m = 0.1m + 0.2m;
Console.WriteLine($"double:  0.1 + 0.2 = {d}");
Console.WriteLine($"decimal: 0.1 + 0.2 = {m}");
Console.WriteLine($"double equals 0.3?  {d == 0.3}");
Console.WriteLine($"decimal equals 0.3? {m == 0.3m}");
```

Expected output:

```text
int:  -2147483648 to 2147483647
long: -9223372036854775808 to 9223372036854775807
byte: 0 to 255
Bytes: int 4, long 8, double 8, decimal 16
double:  0.1 + 0.2 = 0.30000000000000004
decimal: 0.1 + 0.2 = 0.3
double equals 0.3?  False
decimal equals 0.3? True
```

- `MinValue` and `MaxValue` are constants defined on every numeric type.
- `sizeof` gives the size in bytes of a built-in value type.
- The `double` sum is the closest binary number to 0.3, which is slightly larger; .NET prints the shortest
  text that represents it exactly, so you see the error.
- The `decimal` sum is exactly `0.3`. This is why money is stored in `decimal`.

#### Example: Copying values and working with char

```csharp
int a = 5;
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
Console.WriteLine($"default(int) = {notSet}");
```

Expected output:

```text
a = 5, b = 10
first = Hello, second = Hello world
C has the code 67
The next letter is D
Is it a letter? True; a digit? False
default(int) = 0
```

- `int` is a value type: `b = a` copies the number, so changing `b` does not affect `a`.
- `string` is a reference type, but immutable: `second + " world"` builds a new string and `second` now refers
  to it, while `first` still refers to `"Hello"`.
- A `char` is stored as a number (its UTF-16 code). `(int)letter` shows it; `letter + 1` is an `int` (68) that
  `(char)` turns back into a character.
- `char.IsLetter` and `char.IsDigit` are helper methods of the `char` type.

## Common mistakes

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
