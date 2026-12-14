## Learning objectives

By the end of this lesson you will be able to:

- declare and define functions with parameters and return values,
- separate a declaration (prototype) from its definition,
- explain pass-by-value and why a function cannot change the caller's variable,
- use default arguments and function overloading,
- write `inline`, `constexpr` and `[[nodiscard]]` functions where they help.

## Why functions

A function gives a name to a piece of logic so you can reuse, test and understand it separately. A good function does one thing, has a name that says what it does and keeps its parameter list short.

```cpp
double average(double a, double b) {   // return type, name, parameters
    return (a + b) / 2;
}
```

A function that returns nothing has the return type `void`. `main` is special: it returns `int` and reaching its end implies `return 0;`.

## Declaration and definition

C++ reads a file from top to bottom, so a function must be **declared** before its first use. A declaration (prototype) states the signature; the definition provides the body and may come later:

```cpp
int square(int x);            // declaration
int main() { return square(4); }
int square(int x) { return x * x; }   // definition
```

In larger programs declarations live in header files (Module 16 shows the multi-file layout).

## Pass by value

Arguments are **copied** into the parameters. Changing a parameter inside the function does not change the caller's variable. Passing by reference (next module) is the alternative when the function must modify the original or when a copy would be expensive.

## Default arguments

`void greet(std::string name, std::string greeting = "Hello")` can be called as `greet("Ana")`. Defaults are given once, in the declaration, and only for the rightmost parameters.

## Overloading

Several functions may share a name if their parameter lists differ. The compiler chooses the best match from the argument types:

```cpp
int    max_of(int a, int b);
double max_of(double a, double b);
```

The return type alone cannot distinguish overloads.

## Useful specifiers

- `constexpr` allows evaluation at compile time when the arguments are constants.
- `inline` is a linker instruction (many definitions allowed, needed for header-defined functions) rather than a speed command.
- `[[nodiscard]]` makes the compiler warn when a caller ignores the returned value, helpful for error codes and pure computations.

#### Example: Functions with parameters, return values and void

```cpp
#include <iostream>
#include <string>

double average(double a, double b) { return (a + b) / 2; }

bool is_leap_year(int year) {
    return (year % 4 == 0 && year % 100 != 0) || year % 400 == 0;
}

void print_banner(const std::string& title) {
    std::cout << "== " << title << " ==\n";
}

int main() {
    print_banner("Results");
    std::cout << "average(7, 10) = " << average(7, 10) << '\n';
    for (int y : {1900, 2000, 2024, 2025}) {
        std::cout << y << (is_leap_year(y) ? " is" : " is not") << " a leap year\n";
    }
}
```

Expected output:

```text
== Results ==
average(7, 10) = 8.5
1900 is not a leap year
2000 is a leap year
2024 is a leap year
2025 is not a leap year
```

`average` returns a `double`; `is_leap_year` returns a `bool` used directly in a conditional expression; `print_banner` returns nothing. The leap-year rule: divisible by 4, except centuries, unless divisible by 400.

#### Example: Pass by value does not change the caller

```cpp
#include <iostream>

void try_to_change(int n) {
    n = 99;
    std::cout << "inside: " << n << '\n';
}

int main() {
    int value = 5;
    try_to_change(value);
    std::cout << "outside: " << value << '\n';
}
```

Expected output:

```text
inside: 99
outside: 5
```

The function worked on a copy. To modify the caller's variable you need a reference parameter, which Module 6 introduces.

#### Example: Default arguments and overloading

```cpp
#include <iostream>
#include <string>

std::string greet(const std::string& name, const std::string& greeting = "Hello") {
    return greeting + ", " + name + "!";
}

int max_of(int a, int b) { return a > b ? a : b; }
double max_of(double a, double b) { return a > b ? a : b; }
std::string max_of(const std::string& a, const std::string& b) { return a > b ? a : b; }

int main() {
    std::cout << greet("Ana") << '\n';
    std::cout << greet("Ben", "Good morning") << '\n';
    std::cout << max_of(3, 8) << ' ' << max_of(2.5, 1.5) << ' ' << max_of(std::string("pear"), std::string("apple")) << '\n';
}
```

Expected output:

```text
Hello, Ana!
Good morning, Ben!
8 2.5 pear
```

The compiler selects the overload from the argument types: `int`, `double` and `std::string`. A literal such as `"pear"` would be a `const char*`, which is why the example wraps it in `std::string`.

#### Example: constexpr and [[nodiscard]]

```cpp
#include <iostream>

constexpr int square(int x) { return x * x; }

[[nodiscard]] bool in_range(int value, int lo, int hi) { return value >= lo && value <= hi; }

int main() {
    constexpr int area = square(12);       // computed by the compiler
    static_assert(area == 144, "square is broken");
    std::cout << area << '\n';
    if (in_range(7, 1, 10)) std::cout << "7 is in range\n";
    // in_range(7, 1, 10);  // warning: ignoring return value of a [[nodiscard]] function
}
```

Expected output:

```text
144
7 is in range
```

`static_assert` proves at compile time that `square(12)` equals 144. The commented call would trigger a warning because the result is discarded.

## Common mistakes

- Calling a function before it is declared.
- Expecting a parameter change to affect the caller (pass by value).
- Forgetting `return` in a non-void function: undefined behaviour if the end is reached.
- Ambiguous overloads such as `f(int)` and `f(long)` called with `f(3.5)`; the compiler may refuse to guess.
- Putting default arguments in both the declaration and the definition.
