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

#### Example: Reading a line, an integer and a double

```cpp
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
```

Input used for this run:

```text
Meera Iyer
19
8.7
```

Expected output:

```text
Name: Age: GPA:
Hello, Meera Iyer!
Next year you will be 20.
GPA out of 10: 8.7
```

- `std::getline` reads the full line `Meera Iyer` including the space; `>>` would only have read `Meera`.
- `std::cin >> age` reads `19`, then `std::cin >> gpa` skips the newline and reads `8.7`.
- Because the input comes from a file in this run, the typed text is not echoed, so the three prompts appear on one line. Typing at a keyboard you would see each answer after its prompt.
- `'\n'` before "Hello" starts a new line after the prompts.

#### Example: Formatting a price table

```cpp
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
```

Expected output:

```text
Item          Cost
Pen           1.50
Notebook     12.75
Bag         899.00
Total       913.25
Order number: 004217
Pi to 4 places: 3.1416
```

- `std::fixed << std::setprecision(2)` makes every later floating-point value print with exactly two decimals.
- Each row prints a left-aligned 10-character name column and a right-aligned 8-character number column. `setw` must be repeated for every item.
- `std::setfill('0')` pads the order number with zeros to width 6; it is sticky, so it is reset to a space afterwards.
- `setprecision(4)` with `fixed` rounds pi to four decimals: 3.1416.

#### Example: Explicit and implicit conversions

```cpp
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
```

Expected output:

```text
int division: 3
with static_cast: 3.5
9.99 as int: 9
code of A: 65, next letter: B
0u - 1 = 4294967295
int max: 2147483647
true + true = 2
```

- `7 / 2` with two ints is 3; converting `total` to `double` first gives 3.5.
- `static_cast<int>(9.99)` truncates to 9; it does **not** round.
- Assigning a `char` to an `int` gives its character code (65 for `A`). `letter + 1` is the `int` 66, cast back to `char` it is `B`.
- Unsigned arithmetic wraps: 0 - 1 becomes 2^32 - 1.
- `std::numeric_limits<int>::max()` reports the largest `int`.
- `bool` values take part in arithmetic as 1 and 0.
