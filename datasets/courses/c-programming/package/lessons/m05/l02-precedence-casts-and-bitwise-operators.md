## Learning objectives

By the end of this lesson you will be able to:

- predict the result of expressions using operator precedence,
- convert between types with casts and understand implicit conversion,
- use the bitwise operators for simple tasks,
- avoid the common sources of surprising results.

## Precedence and associativity

When an expression has several operators, C evaluates them in a fixed order.

| Higher to lower | Operators |
|-----------------|-----------|
| 1 | `++` `--` (postfix), function call, `[]` |
| 2 | `!` unary `-` unary `+` prefix `++` `--` cast, `sizeof` |
| 3 | `*` `/` `%` |
| 4 | `+` `-` |
| 5 | `<` `<=` `>` `>=` |
| 6 | `==` `!=` |
| 7 | `&&` |
| 8 | `\|\|` |
| 9 | `=` and compound assignment (right to left) |

You do not need to memorise the table. **Use brackets** to make the order obvious:

```c
#include <stdio.h>

int main(void) {
    int result = 2 + 3 * 4;          // 14, multiplication first
    int bracketed = (2 + 3) * 4;     // 20
    int ok = (5 > 3) && (2 + 2 == 4);
    printf("%d %d %d\n", result, bracketed, ok);
    return 0;
}
```

```text
14 20 1
```

## Type conversion

When operands have different types, C converts the smaller type to the larger one. An `int` mixed with a `double` becomes a `double`. Assigning a `double` to an `int` drops the fraction (it truncates towards zero).

A **cast** requests a conversion explicitly:

```c
#include <stdio.h>

int main(void) {
    int total = 17;
    int count = 4;
    double wrong = total / count;           // 4.00, integer division first
    double right = (double)total / count;   // 4.25
    int truncated = (int)8.99;              // 8
    printf("%.2f %.2f %d\n", wrong, right, truncated);
    return 0;
}
```

```text
4.00 4.25 8
```

The cast applies to `total` before the division, so the division is done in floating point.

## Bitwise operators

They work on the individual bits of integers.

| Operator | Meaning | Example (`a = 12`, `b = 10`) |
|----------|---------|------------------------------|
| `&` | AND | `a & b` is `8` |
| `\|` | OR | `a \| b` is `14` |
| `^` | XOR | `a ^ b` is `6` |
| `~` | NOT | `~a` flips every bit |
| `<<` | shift left | `1 << 3` is `8` |
| `>>` | shift right | `16 >> 2` is `4` |

A common use is a set of on/off flags in one number:

```c
#include <stdio.h>

int main(void) {
    unsigned int flags = 0;
    flags |= 1u << 0;            // switch bit 0 on
    flags |= 1u << 2;            // switch bit 2 on
    printf("flags = %u\n", flags);
    printf("bit 2 is %s\n", (flags & (1u << 2)) ? "on" : "off");
    flags &= ~(1u << 2);         // switch bit 2 off
    printf("flags = %u\n", flags);
    return 0;
}
```

```text
flags = 5
bit 2 is on
flags = 1
```

Use `unsigned` types for bit operations. Shifting a signed value into the sign bit, or shifting by more than the width of the type, is undefined.

## Common mistakes

- **Confusing `&` with `&&`.** `&` works on bits; `&&` is the logical operator.
- **Relying on the order of side effects.** `i = i++ + ++i;` has no defined result. Do not modify a variable twice in one expression.
- **Casting after the division.** `(double)(a / b)` has already lost the fraction.
- **Forgetting brackets** around a bit test: `flags & 4 == 4` is parsed as `flags & (4 == 4)`.

## Key points

- Use brackets rather than relying on precedence.
- `(double)total / count` performs a floating-point division; `(double)(total / count)` does not.
- Bitwise operators act on bits; use `unsigned` for them.
