## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, relational and logical operators,
- explain integer division and the remainder operator,
- distinguish `=` from `==`,
- use compound assignment and increment operators.

## Arithmetic operators

| Operator | Meaning | Example | Result |
|----------|---------|---------|--------|
| `+` | addition | `7 + 2` | `9` |
| `-` | subtraction | `7 - 2` | `5` |
| `*` | multiplication | `7 * 2` | `14` |
| `/` | division | `7 / 2` | `3` |
| `%` | remainder | `7 % 2` | `1` |

When **both** operands are integers, `/` discards the fraction. To get a decimal result at least one operand must be a floating-point number.

```c
#include <stdio.h>

int main(void) {
    int a = 7;
    int b = 2;
    printf("%d / %d = %d\n", a, b, a / b);
    printf("%d %% %d = %d\n", a, b, a % b);
    printf("%d / %.1f = %.2f\n", a, 2.0, a / 2.0);
    return 0;
}
```

```text
7 / 2 = 3
7 % 2 = 1
7 / 2.0 = 3.50
```

To print a literal percent sign write `%%`. The remainder operator works only on integers. Dividing an integer by zero is undefined behaviour, so check the divisor first.

## Compound assignment and increment

```c
#include <stdio.h>

int main(void) {
    int x = 10;
    x += 5;     // x = x + 5, now 15
    x *= 2;     // x = x * 2, now 30
    x -= 4;     // now 26
    x /= 5;     // now 5
    x++;        // now 6
    x--;        // now 5
    printf("%d\n", x);
    return 0;
}
```

```text
5
```

`x++` and `++x` both add one. As the *whole statement* they behave the same. They differ only when the result is used in a larger expression, which is a good reason to keep them as separate statements.

## Relational operators

They compare two values and produce `1` (true) or `0` (false): `==`, `!=`, `<`, `>`, `<=`, `>=`.

```c
#include <stdio.h>

int main(void) {
    int marks = 55;
    printf("%d\n", marks >= 40);
    printf("%d\n", marks == 100);
    printf("%d\n", marks != 0);
    return 0;
}
```

```text
1
0
1
```

In C, **any non-zero value counts as true and zero counts as false** when used as a condition.

## Logical operators

| Operator | Meaning |
|----------|---------|
| `&&` | AND: true if both sides are true |
| `\|\|` | OR: true if at least one side is true |
| `!` | NOT: reverses true and false |

`&&` and `||` use **short-circuit evaluation**: the right side is not evaluated when the left side already decides the result. This is useful and safe for guards such as `b != 0 && a / b > 2`, because the division is skipped when `b` is zero.

## Common mistakes

- **`=` instead of `==` in a condition.** `if (x = 5)` assigns 5 to `x` and is always true. The compiler warns with `-Wall`.
- **Integer division by accident.** `average = total / count` with two `int` operands loses the fraction.
- **Comparing floating-point numbers with `==`.** Use a tolerance.
- **Writing `a < b < c`.** It does not test that `b` lies between them; use `a < b && b < c`.

## Key points

- `/` on two integers truncates; `%` gives the remainder.
- `=` assigns, `==` compares, and any non-zero value is true.
- `&&` and `||` short-circuit.
