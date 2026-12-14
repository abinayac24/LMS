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

#### Example: Arithmetic, increment and compound assignment

```cpp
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
```

Expected output:

```text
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
```

- `a / b` with two `int`s is integer division: 17 / 5 is 3 with remainder 2.
- `17.0 / 5` has a `double` operand, so the division is real: 3.4.
- Negative operands truncate toward zero: -3 and remainder -2 (because -3 x 5 + -2 = -17).
- `y = x++` copies the old value 5 into `y`, then `x` becomes 6. `z = ++x` first makes `x` 7, then copies 7.
- The compound assignments run one after another: 7+3=10, 10x2=20, 20-4=16, 16/3=5 (integer division), 5%3=2.

#### Example: Comparisons, logic and precedence

```cpp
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
```

Expected output:

```text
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
```

- Comparisons are put in parentheses because `<<` has higher precedence than `>=`, `==` and `&&`; without them the code would not compile or would mean something else.
- `std::boolalpha` prints `true`/`false`.
- `age >= 18 && member` is false because `member` is false; with `||` one true side is enough.
- In the safe check, `count != 0` is false, so `&&` stops and `total / count` (a division by zero) never runs.
- The last three lines show precedence (`*` before `+`) and left-to-right grouping of `-`.
