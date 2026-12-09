## Learning objectives

By the end of this lesson you will be able to:

- choose between `if` and `switch`,
- write a `switch` with `case`, `break` and `default`,
- recognise and use deliberate fall-through,
- use the conditional (ternary) operator.

## switch

A `switch` compares one integer or character expression with several constant values. It is clearer than a long `else if` chain when you compare a single value for equality.

```c
#include <stdio.h>

int main(void) {
    int day = 3;

    switch (day) {
    case 1:
        printf("Monday\n");
        break;
    case 2:
        printf("Tuesday\n");
        break;
    case 3:
        printf("Wednesday\n");
        break;
    default:
        printf("Another day\n");
        break;
    }
    return 0;
}
```

```text
Wednesday
```

Rules:

- the expression must be an integer type (including `char` and `enum`), not a string or a `double`,
- every `case` value must be a constant and unique,
- `default` runs when nothing matches; put it last and keep its `break`.

## break and fall-through

Without `break`, execution **falls through** into the next case. That is usually a bug, but it is useful for grouping:

```c
#include <stdio.h>

int main(void) {
    char c = 'e';

    switch (c) {
    case 'a':
    case 'e':
    case 'i':
    case 'o':
    case 'u':
        printf("%c is a vowel\n", c);
        break;
    default:
        printf("%c is not a vowel\n", c);
        break;
    }
    return 0;
}
```

```text
e is a vowel
```

If you intend a fall-through that does work in between, add a comment saying so; compilers warn about unmarked cases with `-Wextra`.

## The conditional operator

`condition ? value_if_true : value_if_false` is an expression, not a statement, which makes it handy inside `printf` or an initialiser:

```c
#include <stdio.h>

int main(void) {
    int n = 7;
    const char *kind = (n % 2 == 0) ? "even" : "odd";
    printf("%d is %s\n", n, kind);

    int a = 12, b = 20;
    int larger = (a > b) ? a : b;
    printf("Larger: %d\n", larger);
    return 0;
}
```

```text
7 is odd
Larger: 20
```

Keep it for short choices. Do not nest several ternaries; use `if`.

## Choosing the construct

| Situation | Use |
|-----------|-----|
| A range or a combined condition | `if` / `else if` |
| One integer or character compared with several constants | `switch` |
| Choose one of two values | `?:` |

## Common mistakes

- **Missing `break`** so that the next case also runs.
- **Duplicate case labels**, which is a compile error.
- **Declaring a variable directly after a `case` label** without braces. Wrap the case body in `{ }` if it needs its own variables.
- **Using a string in a `switch`.** Strings cannot be switched on in C.

## Key points

- `switch` handles one integer expression and many constant values.
- Remember `break`; use fall-through only on purpose.
- `?:` chooses between two values in one expression.
