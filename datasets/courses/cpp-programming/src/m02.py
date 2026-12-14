from h import L, C, Q, A, M
from links import links

types = L("Variables, Constants and Fundamental Types", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- declare and initialise variables of the fundamental types,
- choose a suitable type for integers, real numbers, characters and truth values,
- use `const`, `constexpr` and `auto` correctly,
- explain why brace initialisation protects you from narrowing.

## What a variable is

A **variable** is a named piece of memory that holds a value of a fixed **type**. The type decides how many bytes are used, which values are possible and which operations are allowed. You declare a variable by writing its type, its name and (almost always) an initial value:

```cpp
int count = 0;
double price = 19.99;
```

A variable declared inside a function without an initial value, such as `int count;`, contains an unpredictable leftover value until you assign one. Reading it is undefined behaviour. Make it a habit to initialise every variable at its declaration.

## Fundamental types

| Type | Typical size | Holds | Example literal |
|---|---|---|---|
| `bool` | 1 byte | `true` or `false` | `true` |
| `char` | 1 byte | one character (a small integer code) | `'A'` |
| `int` | 4 bytes | whole numbers, about -2.1 to +2.1 billion | `42` |
| `long long` | 8 bytes | larger whole numbers, about +/- 9.2 x 10^18 | `8'100'000'000LL` |
| `unsigned int` | 4 bytes | non-negative whole numbers up to about 4.29 billion | `42u` |
| `float` | 4 bytes | real numbers, about 7 significant digits | `3.14f` |
| `double` | 8 bytes | real numbers, about 15-16 significant digits | `3.14` |

The standard fixes only minimum sizes; the table shows what you get on all common desktop platforms. When an exact width matters (file formats, network protocols) use the fixed-width types from `<cstdint>`, such as `std::int32_t` and `std::uint64_t`.

Use `int` for ordinary counting, `double` for measurements and money calculations in exercises (real financial software uses integer cents or decimal libraries), `bool` for yes/no and `char` for single characters. The apostrophe in `8'100'000'000` is a **digit separator** (C++14); it only helps readability.

## Naming rules

- Names consist of letters, digits and `_`, and must not start with a digit.
- They are case sensitive: `total` and `Total` are different.
- Keywords such as `int`, `class` or `return` cannot be names.
- Choose descriptive names: `student_count` instead of `sc`. This course uses `snake_case` for variables, a common style; `camelCase` is also widespread. Be consistent within a project.

## Ways to initialise

```cpp
int a = 7;     // copy initialisation
int b(8);      // direct initialisation
int c{9};      // brace (list) initialisation
int d{};       // value initialisation: 0
```

Brace initialisation is the most uniform form and it refuses **narrowing conversions**, conversions that might lose information:

```cpp
int x = 3.7;   // compiles: x becomes 3 (the fraction is silently dropped)
int y{3.7};    // error: narrowing conversion from double to int
```

That protection is why many style guides recommend braces.

## Constants: const and constexpr

A value that must not change should say so:

- `const` means "this variable cannot be modified after initialisation". The value may come from a calculation at run time.
- `constexpr` means "this value is known at compile time". It is the right choice for fixed quantities such as days per week, and it allows the compiler to use the value in other compile-time computations.

```cpp
const double rate = read_rate();          // known only at run time
constexpr int days_per_week = 7;          // known while compiling
constexpr int hours_per_week = days_per_week * 24;
```

Prefer named constants to "magic numbers" scattered in the code.

## auto

`auto` lets the compiler deduce the type from the initialiser. `auto e = 2.5;` makes `e` a `double`, `auto f = 10;` an `int`. Use `auto` when the type is obvious from the right-hand side or long to write (you will meet such types with iterators in Module 10). Do not use it to hide the type when the reader needs to know it.

## Common mistakes

- **Uninitialised variables**: `int sum; sum += 5;` reads garbage. Write `int sum = 0;`.
- **Integer overflow**: `int` cannot hold 3 billion. For large counts use `long long`. Signed overflow is undefined behaviour, not a wrap-around.
- **Expecting `float` to be exact**: `0.1 + 0.2` is not exactly `0.3` in binary floating point. Compare real numbers with a tolerance.
- **Writing `'A'` and `"A"` as if they were the same**: the first is a `char`, the second a string literal of two characters (`A` and the terminating zero).
- **Changing a `const`**: the compiler rejects it, which is exactly the point.
""", code=[
    C("Fundamental types in action", r"""
#include <iostream>

int main() {
    int age = 21;
    double height = 1.75;
    char grade = 'A';
    bool enrolled = true;
    long long population = 8'100'000'000LL;

    std::cout << "age: " << age << '\n';
    std::cout << "height: " << height << '\n';
    std::cout << "grade: " << grade << '\n';
    std::cout << "enrolled: " << enrolled << '\n';
    std::cout << std::boolalpha << "enrolled (boolalpha): " << enrolled << '\n';
    std::cout << "population: " << population << '\n';
    std::cout << "sizeof(char) = " << sizeof(char)
              << ", sizeof(int) = " << sizeof(int)
              << ", sizeof(double) = " << sizeof(double)
              << ", sizeof(long long) = " << sizeof(long long) << '\n';
}
""", r"""
age: 21
height: 1.75
grade: A
enrolled: 1
enrolled (boolalpha): true
population: 8100000000
sizeof(char) = 1, sizeof(int) = 4, sizeof(double) = 8, sizeof(long long) = 8
""", r"""
- Each variable is declared with its type and initialised in the same statement.
- A `bool` prints as `1` or `0` by default. The manipulator `std::boolalpha` switches the stream to `true`/`false`, and it stays switched for later output.
- `8'100'000'000LL` does not fit in an `int`, so it is a `long long` literal (`LL` suffix) stored in a `long long` variable.
- `sizeof` gives the size of a type in bytes. The values shown are those of a typical 64-bit Linux, Windows or macOS system.
"""),
    C("Initialisation, constants and auto", r"""
#include <iostream>

int main() {
    int a = 7;
    int b(8);
    int c{9};
    int d{};
    auto e = 2.5;
    auto f = 10;

    const double pi = 3.14159;
    constexpr int days_per_week = 7;
    constexpr int hours_per_week = days_per_week * 24;

    std::cout << a << ' ' << b << ' ' << c << ' ' << d << '\n';
    std::cout << "e * f = " << e * f << '\n';
    std::cout << "Area of a circle with r = 2: " << pi * 2 * 2 << '\n';
    std::cout << "Hours per week: " << hours_per_week << '\n';
}
""", r"""
7 8 9 0
e * f = 25
Area of a circle with r = 2: 12.5664
Hours per week: 168
""", r"""
- The four integers show the four initialisation forms; `int d{};` is zero.
- `e` is deduced as `double` and `f` as `int`; their product is the `double` 25, printed without decimals because the value is whole.
- `pi * 2 * 2` is 12.56636. By default `std::cout` prints **6 significant digits**, so you see `12.5664`. The next lesson shows how to control this.
- `hours_per_week` is computed by the compiler from another `constexpr`.
"""),
], links=links("types", "auto", "implicit"))

operators = L("Operators and Expressions", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- use the arithmetic, assignment, increment, comparison and logical operators,
- predict the result of integer division and the remainder operator,
- apply operator precedence and use parentheses to make intent clear,
- explain short-circuit evaluation.

## Arithmetic operators

| Operator | Meaning | `17 op 5` |
|---|---|---|
| `+` | addition | 22 |
| `-` | subtraction | 12 |
| `*` | multiplication | 85 |
| `/` | division | 3 (integer division) |
| `%` | remainder (integers only) | 2 |

When **both** operands are integers, `/` performs **integer division** and discards the fraction (it truncates toward zero, so `-17 / 5` is `-3`). If at least one operand is a floating-point value, the division is a real division: `17.0 / 5` is `3.4`. The remainder `%` has the sign of the left operand: `-17 % 5` is `-2`. A common use of `%` is testing divisibility: `n % 2 == 0` means `n` is even.

Dividing an integer by zero is undefined behaviour; always check divisors that come from data.

## Assignment and compound assignment

`=` stores a value. The compound operators combine an operation with assignment: `x += 3` means `x = x + 3`, and similarly `-=`, `*=`, `/=`, `%=`.

## Increment and decrement

`++x` (pre-increment) adds one and yields the **new** value; `x++` (post-increment) adds one but yields the **old** value. When the result is not used, as in a loop's `++i`, both do the same; prefer `++i` out of habit, because for iterator types (Module 10) it can be cheaper. Never modify the same variable twice in one expression (`i = i++ + ++i;`): the result is unspecified or undefined.

## Comparison and logical operators

| Operator | Meaning |
|---|---|
| `==`, `!=` | equal, not equal |
| `<`, `<=`, `>`, `>=` | ordering |
| `&&` | logical AND: true only if both sides are true |
| `\|\|` | logical OR: true if at least one side is true |
| `!` | logical NOT |

Comparisons produce a `bool`. `&&` and `||` use **short-circuit evaluation**: the right side is evaluated only if the left side does not already decide the result. This lets you write safe guards such as `count != 0 && total / count > 10`, where the division never runs when `count` is zero.

## Precedence and associativity

Operators with higher precedence bind first: `*`, `/`, `%` before `+` and `-`, which come before comparisons, which come before `&&`, which comes before `||`, and assignment is almost last. Operators of equal precedence group according to their associativity; arithmetic is left to right, so `10 - 4 - 3` is `(10 - 4) - 3`, which is 3.

| Expression | Evaluated as | Value |
|---|---|---|
| `2 + 3 * 4` | `2 + (3 * 4)` | 14 |
| `(2 + 3) * 4` | as written | 20 |
| `10 - 4 - 3` | `(10 - 4) - 3` | 3 |
| `a > 0 && b > 0 \|\| c > 0` | `(a > 0 && b > 0) \|\| (c > 0)` | depends |

When an expression mixes several kinds of operators, add parentheses. Readers should not need the precedence table.

## Common mistakes

- **`=` instead of `==` in a comparison**: `if (x = 5)` assigns 5 and is always true. GCC warns with `-Wall`.
- **Integer division by accident**: `double avg = total / count;` with two `int` operands divides as integers first. Convert one operand: `static_cast<double>(total) / count`.
- **Using `%` with `double`**: it does not compile; use `std::fmod` from `<cmath>`.
- **Chained comparisons**: `0 < x < 10` does not mean what it means in mathematics. It compares `(0 < x)`, a `bool`, with 10. Write `0 < x && x < 10`.
- **Writing `&` or `|` instead of `&&` or `||`**: the single forms are bitwise operators and do not short-circuit.
""", code=[
    C("Arithmetic, increment and compound assignment", r"""
#include <iostream>

int main() {
    int a = 17;
    int b = 5;
    std::cout << "a + b = " << a + b << '\n';
    std::cout << "a - b = " << a - b << '\n';
    std::cout << "a * b = " << a * b << '\n';
    std::cout << "a / b = " << a / b << '\n';
    std::cout << "a % b = " << a % b << '\n';
    std::cout << "17.0 / 5 = " << 17.0 / 5 << '\n';
    std::cout << "-17 / 5 = " << -17 / 5 << ", -17 % 5 = " << -17 % 5 << '\n';

    int x = 5;
    int y = x++;            // y gets the old value
    std::cout << "after y = x++: x = " << x << ", y = " << y << '\n';
    int z = ++x;            // z gets the new value
    std::cout << "after z = ++x: x = " << x << ", z = " << z << '\n';

    x += 3;  std::cout << "x += 3 -> " << x << '\n';
    x *= 2;  std::cout << "x *= 2 -> " << x << '\n';
    x -= 4;  std::cout << "x -= 4 -> " << x << '\n';
    x /= 3;  std::cout << "x /= 3 -> " << x << '\n';
    x %= 3;  std::cout << "x %= 3 -> " << x << '\n';
}
""", r"""
a + b = 22
a - b = 12
a * b = 85
a / b = 3
a % b = 2
17.0 / 5 = 3.4
-17 / 5 = -3, -17 % 5 = -2
after y = x++: x = 6, y = 5
after z = ++x: x = 7, z = 7
x += 3 -> 10
x *= 2 -> 20
x -= 4 -> 16
x /= 3 -> 5
x %= 3 -> 2
""", r"""
- `a / b` with two `int`s is integer division: 17 / 5 is 3 with remainder 2.
- `17.0 / 5` has a `double` operand, so the division is real: 3.4.
- Negative operands truncate toward zero: -3 and remainder -2 (because -3 x 5 + -2 = -17).
- `y = x++` copies the old value 5 into `y`, then `x` becomes 6. `z = ++x` first makes `x` 7, then copies 7.
- The compound assignments run one after another: 7+3=10, 10x2=20, 20-4=16, 16/3=5 (integer division), 5%3=2.
"""),
    C("Comparisons, logic and precedence", r"""
#include <iostream>

int main() {
    int age = 20;
    bool member = false;
    int count = 0;
    int total = 50;

    std::cout << std::boolalpha;
    std::cout << "age >= 18: " << (age >= 18) << '\n';
    std::cout << "age == 20: " << (age == 20) << '\n';
    std::cout << "age != 20: " << (age != 20) << '\n';
    std::cout << "adult and member: " << (age >= 18 && member) << '\n';
    std::cout << "adult or member: " << (age >= 18 || member) << '\n';
    std::cout << "not member: " << !member << '\n';

    // Short-circuit: the division is never evaluated because count is 0
    std::cout << "safe check: " << (count != 0 && total / count > 10) << '\n';

    std::cout << "2 + 3 * 4 = " << 2 + 3 * 4 << '\n';
    std::cout << "(2 + 3) * 4 = " << (2 + 3) * 4 << '\n';
    std::cout << "10 - 4 - 3 = " << 10 - 4 - 3 << '\n';
}
""", r"""
age >= 18: true
age == 20: true
age != 20: false
adult and member: false
adult or member: true
not member: true
safe check: false
2 + 3 * 4 = 14
(2 + 3) * 4 = 20
10 - 4 - 3 = 3
""", r"""
- Comparisons are put in parentheses because `<<` has higher precedence than `>=`, `==` and `&&`; without them the code would not compile or would mean something else.
- `std::boolalpha` prints `true`/`false`.
- `age >= 18 && member` is false because `member` is false; with `||` one true side is enough.
- In the safe check, `count != 0` is false, so `&&` stops and `total / count` (a division by zero) never runs.
- The last three lines show precedence (`*` before `+`) and left-to-right grouping of `-`.
"""),
], links=links("arith", "precedence"))

io = L("Input, Formatted Output and Type Conversions", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- read numbers and text from the keyboard with `std::cin` and `std::getline`,
- format numbers with `std::fixed`, `std::setprecision`, `std::setw` and `std::setfill`,
- convert between types explicitly with `static_cast`,
- recognise implicit conversions and the wrap-around of unsigned types.

## Reading input

`std::cin` is the standard input stream. The extraction operator `>>` reads one value and converts it to the variable's type, skipping leading whitespace (spaces, tabs, newlines):

```cpp
int age;
std::cin >> age;
```

`>>` stops at whitespace, so it reads single words or numbers. To read a whole line, including spaces, use `std::getline(std::cin, text)` from `<string>`.

Mixing them needs care: after `std::cin >> age;` the newline you typed is still waiting in the input. A following `std::getline` would read that empty rest of the line. Either read the line first (as in the example), or skip the leftover with `std::cin >> std::ws` before calling `getline`.

If the input does not match the type (letters where a number is expected), the stream enters a **fail state** and further reads do nothing. You can test it with `if (!std::cin)`; Module 12 covers recovery and validation.

When input comes from a file or a test system instead of a keyboard (as in this course's verified examples), the characters you type are not shown in the output. That is why the prompts in the first example appear one after another on one line.

## Formatting output

The header `<iomanip>` provides **manipulators** that change how the next values are printed.

| Manipulator | Effect | Sticky? |
|---|---|---|
| `std::fixed` | fixed-point notation (no exponent) | yes |
| `std::setprecision(n)` | with `fixed`: n digits after the decimal point; otherwise n significant digits | yes |
| `std::setw(n)` | minimum width of the **next** item only | no |
| `std::left`, `std::right` | alignment inside the width | yes |
| `std::setfill(c)` | padding character | yes |
| `std::boolalpha` | `true`/`false` instead of `1`/`0` | yes |

"Sticky" settings stay in effect for every later output to that stream until changed; `setw` applies only to the next item. Tables are built by giving every column a fixed width.

## Implicit conversions

C++ converts between arithmetic types automatically in many places:

- In mixed arithmetic the "smaller" operand is converted: `int + double` becomes `double + double`.
- Assigning a `double` to an `int` drops the fraction (truncates toward zero).
- `char` is an integer type: `'A'` has the code 65 in ASCII, and `'A' + 1` is the `int` 66.
- `bool` converts to 0 or 1, and any non-zero number converts to `true`.

Implicit conversions are convenient but can hide bugs. When you mean a conversion, write it.

## Explicit conversions: static_cast

`static_cast<T>(value)` converts `value` to type `T` and documents your intention:

```cpp
double average = static_cast<double>(total) / count;
int whole = static_cast<int>(9.99);         // 9
char next = static_cast<char>('A' + 1);     // 'B'
```

You may see the C-style cast `(double)total` in older code. It works but is harder to search for and can perform dangerous conversions silently; prefer `static_cast`.

## Unsigned wrap-around and overflow

Unsigned types never become negative. Arithmetic on them wraps around modulo 2^N: `0u - 1` is the largest `unsigned int`, 4294967295. Signed overflow, in contrast, is undefined behaviour. `std::numeric_limits<T>` from `<limits>` tells you the range of a type.

## Common mistakes

- **Forgetting the leftover newline** between `cin >>` and `getline`.
- **Expecting `setw` to stick**: it affects only the next output item.
- **Forgetting that `fixed` and `setprecision` stick**, so later numbers unexpectedly show two decimals.
- **Mixing signed and unsigned in comparisons**: `-1 < 1u` is false, because -1 is converted to a huge unsigned value. GCC warns (`-Wsign-compare`).
- **Casting to fix a compile error without understanding it.** A cast tells the compiler "trust me"; make sure you are right.
""", code=[
    C("Reading a line, an integer and a double", r"""
#include <iostream>
#include <string>

int main() {
    std::string name;
    int age = 0;
    double gpa = 0.0;

    std::cout << "Name: ";
    std::getline(std::cin, name);
    std::cout << "Age: ";
    std::cin >> age;
    std::cout << "GPA: ";
    std::cin >> gpa;

    std::cout << '\n' << "Hello, " << name << "!\n";
    std::cout << "Next year you will be " << age + 1 << ".\n";
    std::cout << "GPA out of 10: " << gpa << '\n';
}
""", r"""
Name: Age: GPA:
Hello, Meera Iyer!
Next year you will be 20.
GPA out of 10: 8.7
""", r"""
- `std::getline` reads the full line `Meera Iyer` including the space; `>>` would only have read `Meera`.
- `std::cin >> age` reads `19`, then `std::cin >> gpa` skips the newline and reads `8.7`.
- Because the input comes from a file in this run, the typed text is not echoed, so the three prompts appear on one line. Typing at a keyboard you would see each answer after its prompt.
- `'\n'` before "Hello" starts a new line after the prompts.
""", stdin="Meera Iyer\n19\n8.7\n"),
    C("Formatting a price table", r"""
#include <iomanip>
#include <iostream>

int main() {
    double pen = 1.5;
    double notebook = 12.75;
    double bag = 899.0;

    std::cout << std::fixed << std::setprecision(2);
    std::cout << std::left << std::setw(10) << "Item" << std::right << std::setw(8) << "Cost" << '\n';
    std::cout << std::left << std::setw(10) << "Pen" << std::right << std::setw(8) << pen << '\n';
    std::cout << std::left << std::setw(10) << "Notebook" << std::right << std::setw(8) << notebook << '\n';
    std::cout << std::left << std::setw(10) << "Bag" << std::right << std::setw(8) << bag << '\n';
    std::cout << std::left << std::setw(10) << "Total" << std::right << std::setw(8) << pen + notebook + bag << '\n';

    std::cout << "Order number: " << std::setfill('0') << std::setw(6) << 4217 << '\n';
    std::cout << std::setfill(' ');
    std::cout << std::setprecision(4) << "Pi to 4 places: " << 3.14159265 << '\n';
}
""", r"""
Item          Cost
Pen           1.50
Notebook     12.75
Bag         899.00
Total       913.25
Order number: 004217
Pi to 4 places: 3.1416
""", r"""
- `std::fixed << std::setprecision(2)` makes every later floating-point value print with exactly two decimals.
- Each row prints a left-aligned 10-character name column and a right-aligned 8-character number column. `setw` must be repeated for every item.
- `std::setfill('0')` pads the order number with zeros to width 6; it is sticky, so it is reset to a space afterwards.
- `setprecision(4)` with `fixed` rounds pi to four decimals: 3.1416.
"""),
    C("Explicit and implicit conversions", r"""
#include <iostream>
#include <limits>

int main() {
    int total = 7;
    int count = 2;
    std::cout << "int division: " << total / count << '\n';
    std::cout << "with static_cast: " << static_cast<double>(total) / count << '\n';

    double price = 9.99;
    int whole = static_cast<int>(price);
    std::cout << "9.99 as int: " << whole << '\n';

    char letter = 'A';
    int code = letter;
    char next = static_cast<char>(letter + 1);
    std::cout << "code of A: " << code << ", next letter: " << next << '\n';

    unsigned int u = 0;
    u = u - 1;
    std::cout << "0u - 1 = " << u << '\n';
    std::cout << "int max: " << std::numeric_limits<int>::max() << '\n';
    std::cout << "true + true = " << true + true << '\n';
}
""", r"""
int division: 3
with static_cast: 3.5
9.99 as int: 9
code of A: 65, next letter: B
0u - 1 = 4294967295
int max: 2147483647
true + true = 2
""", r"""
- `7 / 2` with two ints is 3; converting `total` to `double` first gives 3.5.
- `static_cast<int>(9.99)` truncates to 9; it does **not** round.
- Assigning a `char` to an `int` gives its character code (65 for `A`). `letter + 1` is the `int` 66, cast back to `char` it is `B`.
- Unsigned arithmetic wraps: 0 - 1 becomes 2^32 - 1.
- `std::numeric_limits<int>::max()` reports the largest `int`.
- `bool` values take part in arithmetic as 1 and 0.
"""),
], links=links("manip", "implicit", "types"))

practice = L("Practice: Types, Operators and Input", 45, r"""
## Learning objectives

- Apply types, operators, input and formatting to small calculation programs.
- Spot integer-division and conversion bugs.

## Beginner exercises

1. **Temperature converter.** Read a temperature in Celsius and print it in Fahrenheit with one decimal (`F = C x 9 / 5 + 32`).
2. **Even or odd.** Read an integer and print `true` if it is even (use `%` and `std::boolalpha`).
3. **Circle.** Read a radius and print circumference and area with three decimals. Store pi as a `constexpr double`.

## Intermediate exercises

4. **Clock format.** Read a number of seconds and print it as `hh:mm:ss` with leading zeros.
5. **Average of three.** Read three integers and print their average with two decimals. Make sure `7 8 8` prints `7.67`, not `7.00`.

## Advanced exercise

6. **Change maker.** Read an amount in rupees (an integer) and print the minimum number of 500, 200, 100, 50, 20, 10, 5, 2 and 1 notes/coins using `/` and `%` only.

## Debugging exercise

This program should print the percentage of passed students (expected `Pass rate: 83.33%`), but prints `Pass rate: 0.00%`. Why?

```cpp
#include <iomanip>
#include <iostream>

int main() {
    int passed = 25;
    int total = 30;
    double rate = passed / total * 100;
    std::cout << std::fixed << std::setprecision(2) << "Pass rate: " << rate << "%\n";
}
```

**Answer.** `passed / total` is integer division: 25 / 30 is 0, and 0 x 100 is 0, which is only then converted to `double`. Fix: `double rate = static_cast<double>(passed) / total * 100;`.

## Real-world scenario: splitting a restaurant bill

Friends want to split a bill. The program reads the bill amount, the tip percentage and the number of people, then prints the tip, the grand total and each person's share with two decimals. A reference solution follows, together with solutions to exercises 1 and 4.
""", code=[
    C("Solution 1: Celsius to Fahrenheit", r"""
#include <iomanip>
#include <iostream>

int main() {
    double celsius = 0.0;
    std::cin >> celsius;
    double fahrenheit = celsius * 9 / 5 + 32;
    std::cout << std::fixed << std::setprecision(1);
    std::cout << celsius << " C = " << fahrenheit << " F\n";
}
""", "36.6 C = 97.9 F", r"""
36.6 x 9 / 5 + 32 = 97.88, which rounds to 97.9 with one decimal. Because `celsius` is a `double`, all arithmetic is real arithmetic.
""", stdin="36.6\n"),
    C("Solution 4: seconds to hh:mm:ss", r"""
#include <iomanip>
#include <iostream>

int main() {
    int seconds = 0;
    std::cin >> seconds;
    int hours = seconds / 3600;
    int minutes = seconds % 3600 / 60;
    int secs = seconds % 60;
    std::cout << std::setfill('0')
              << std::setw(2) << hours << ':'
              << std::setw(2) << minutes << ':'
              << std::setw(2) << secs << '\n';
}
""", "01:02:05", r"""
3725 / 3600 = 1 hour; 3725 % 3600 = 125, and 125 / 60 = 2 minutes; 3725 % 60 = 5 seconds. `setfill('0')` with `setw(2)` adds the leading zeros (remember to repeat `setw` for each field).
""", stdin="3725\n"),
    C("Scenario: bill splitter", r"""
#include <iomanip>
#include <iostream>

int main() {
    double bill = 0.0;
    double tip_percent = 0.0;
    int people = 1;
    std::cin >> bill >> tip_percent >> people;

    double tip = bill * tip_percent / 100.0;
    double grand_total = bill + tip;
    double share = grand_total / people;

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Bill:        " << std::setw(9) << bill << '\n';
    std::cout << "Tip (" << static_cast<int>(tip_percent) << "%):   " << std::setw(9) << tip << '\n';
    std::cout << "Grand total: " << std::setw(9) << grand_total << '\n';
    std::cout << "Each of " << people << ":   " << std::setw(9) << share << '\n';
}
""", r"""
Bill:          1250.00
Tip (10%):      125.00
Grand total:   1375.00
Each of 4:      343.75
""", r"""
- Three values are read in one statement; `>>` can be chained like `<<`.
- The tip is 10 % of 1250 = 125; the total 1375; each share 1375 / 4 = 343.75.
- `setw(9)` right-aligns the amounts so the decimal points line up. `static_cast<int>` prints the percentage without decimals despite `fixed`.
""", stdin="1250 10 4\n"),
])

quiz = L("Quiz: Types, Operators and Conversions", 20, r"""
## Learning objectives

- Check your understanding of types, initialisation, operators, input and conversions.
""", quiz=[
    Q("output", "What does this print?", "`3 2 3.5`",
      "`7 / 2` is integer division (3), `7 % 5` is 2, and `7.0 / 2` is a real division (3.5).",
      code="std::cout << 7 / 2 << ' ' << 7 % 5 << ' ' << 7.0 / 2 << '\\n';"),
    Q("mcq", "Which declaration is rejected by the compiler?", 2,
      "Brace initialisation refuses narrowing from `double` to `int`; the copy-initialised version silently truncates.",
      options=["int a = 3.9;", "double b{3};", "int c{3.9};", "auto d = 3.9;"]),
    Q("truefalse", "`constexpr` values must be computable at compile time.", True,
      "That is the difference from `const`, whose value may come from a run-time calculation."),
    Q("output", "What are `x` and `y` after this code?", "`x` is 6 and `y` is 5.",
      "Post-increment yields the old value (5) and then increments `x` to 6.",
      code="int x = 5;\nint y = x++;"),
    Q("multi", "Which manipulators remain in effect for later output (are sticky)?", [0, 1, 3],
      "`fixed`, `setprecision` and `setfill` stay until changed; `setw` applies only to the next item.",
      options=["std::fixed", "std::setprecision(2)", "std::setw(8)", "std::setfill('0')"]),
    Q("fill", "To convert `int total` to `double` explicitly, write `______<double>(total)`.", "static_cast",
      "`static_cast` is the C++ way to perform a well-defined conversion and make it visible."),
    Q("debug", "The program should print the average 2.5 but prints 2. Fix it.",
      "Convert before dividing: `double avg = static_cast<double>(a + b) / 2;` (or divide by `2.0`).",
      "`(a + b) / 2` is integer division, performed before the result is stored in the `double`.",
      code="int a = 2, b = 3;\ndouble avg = (a + b) / 2;\nstd::cout << avg;"),
    Q("short", "Why can `std::getline` return an empty string right after `std::cin >> number;`?",
      "The newline typed after the number is still in the input; `getline` reads up to it and returns the empty remainder. Use `std::cin >> std::ws` first.",
      "`>>` leaves the delimiter in the stream; `getline` consumes up to and including the next newline."),
    Q("mcq", "What is printed by `std::cout << (0 < 5 < 3);` with `std::boolalpha`?", 0,
      "`0 < 5` is `true` (1), and `1 < 3` is true. Chained comparisons do not work as in mathematics.",
      options=["true", "false", "It does not compile", "5"]),
    Q("truefalse", "Signed integer overflow wraps around exactly like unsigned overflow.", False,
      "Unsigned arithmetic wraps modulo 2^N; signed overflow is undefined behaviour."),
])

assignment = L("Assignment: Fuel Efficiency Report", 50, r"""
## Learning objectives

By the end of this assignment you will be able to:

- read mixed string and floating-point input from `std::cin` in a specified order,
- declare compile-time constants with `constexpr` and avoid magic numbers,
- perform floating-point arithmetic and format numeric columns with `std::fixed`, `std::setprecision`, and `std::setw`,
- select a rating label using the conditional operator (`?:`) based on numeric thresholds.

## Input and edge-case notes

Assume valid positive values for distance and fuel in the primary test case (`Rahul 420.5 31.2`). Pay close attention to column alignment: every numeric line prints a 15-character label (including spaces) followed by an 8-character right-aligned value with two decimal places. Test your binary by piping input from the command line so you can inspect alignment visually.
""", assignment=A(
    "Fuel Efficiency Report",
    r"""
A transport company records each trip as: driver name (one word), kilometres driven and litres of fuel used. Write a program that reads one record from standard input and prints a small report. The fuel price is a fixed constant of 102.50 per litre.
""",
    [
        "Read the driver name, distance (km, `double`) and fuel (litres, `double`) from standard input in that order.",
        "Store the fuel price as a `constexpr double`.",
        "Print kilometres per litre, litres per 100 km and the fuel cost, each with exactly two decimals.",
        "Print a rating: `Efficient` if km per litre is at least 15, otherwise `Average` if at least 10, otherwise `Poor`. (Use the conditional operator `cond ? a : b` or wait for Module 3's `if`.)",
        "Align the labels and values as in the reference output.",
    ],
    [("Correct reading of input", 15), ("Correct calculations", 30), ("Exact two-decimal formatting and alignment", 20),
     ("Rating logic", 15), ("Named constant, clear names, no warnings", 20)],
    ["Litres per 100 km = fuel / distance x 100.",
     "The conditional operator nests: `kmpl >= 15 ? \"Efficient\" : (kmpl >= 10 ? \"Average\" : \"Poor\")`."],
    C("Fuel report reference solution", r"""
#include <iomanip>
#include <iostream>
#include <string>

int main() {
    constexpr double price_per_litre = 102.50;

    std::string driver;
    double distance_km = 0.0;
    double fuel_litres = 0.0;
    std::cin >> driver >> distance_km >> fuel_litres;

    double km_per_litre = distance_km / fuel_litres;
    double litres_per_100 = fuel_litres / distance_km * 100.0;
    double cost = fuel_litres * price_per_litre;
    const char* rating = km_per_litre >= 15 ? "Efficient" : (km_per_litre >= 10 ? "Average" : "Poor");

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Driver:        " << driver << '\n';
    std::cout << "Distance (km): " << std::setw(8) << distance_km << '\n';
    std::cout << "Fuel (L):      " << std::setw(8) << fuel_litres << '\n';
    std::cout << "km per litre:  " << std::setw(8) << km_per_litre << '\n';
    std::cout << "L per 100 km:  " << std::setw(8) << litres_per_100 << '\n';
    std::cout << "Fuel cost:     " << std::setw(8) << cost << '\n';
    std::cout << "Rating:        " << rating << '\n';
}
""", r"""
Driver:        Rahul
Distance (km):   420.50
Fuel (L):         31.20
km per litre:     13.48
L per 100 km:      7.42
Fuel cost:      3198.00
Rating:        Average
""", r"""
420.5 / 31.2 = 13.4775 (shown 13.48); 31.2 / 420.5 x 100 = 7.4197 (7.42); 31.2 x 102.5 = 3198. 13.48 is below 15 but at least 10, so the rating is `Average`. `const char*` holds the chosen string literal (pointers are explained in Module 6; a `std::string` would work as well).
""", stdin="Rahul 420.5 31.2\n"),
))

MODULE = M("Variables, Data Types and Operators",
           "Fundamental types, initialisation, constants, operators and precedence, keyboard input, formatted output and type conversions.",
           [types, operators, io], [practice], [quiz, assignment])
