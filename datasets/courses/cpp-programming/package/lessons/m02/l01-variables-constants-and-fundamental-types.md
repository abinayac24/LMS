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

#### Example: Fundamental types in action

```cpp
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
```

Expected output:

```text
age: 21
height: 1.75
grade: A
enrolled: 1
enrolled (boolalpha): true
population: 8100000000
sizeof(char) = 1, sizeof(int) = 4, sizeof(double) = 8, sizeof(long long) = 8
```

- Each variable is declared with its type and initialised in the same statement.
- A `bool` prints as `1` or `0` by default. The manipulator `std::boolalpha` switches the stream to `true`/`false`, and it stays switched for later output.
- `8'100'000'000LL` does not fit in an `int`, so it is a `long long` literal (`LL` suffix) stored in a `long long` variable.
- `sizeof` gives the size of a type in bytes. The values shown are those of a typical 64-bit Linux, Windows or macOS system.

#### Example: Initialisation, constants and auto

```cpp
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
```

Expected output:

```text
7 8 9 0
e * f = 25
Area of a circle with r = 2: 12.5664
Hours per week: 168
```

- The four integers show the four initialisation forms; `int d{};` is zero.
- `e` is deduced as `double` and `f` as `int`; their product is the `double` 25, printed without decimals because the value is whole.
- `pi * 2 * 2` is 12.56636. By default `std::cout` prints **6 significant digits**, so you see `12.5664`. The next lesson shows how to control this.
- `hours_per_week` is computed by the compiler from another `constexpr`.
