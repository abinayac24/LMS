## Learning objectives

By the end of this lesson you will be able to:

- print values with `printf` and the common format specifiers,
- control width, precision and alignment,
- use escape sequences,
- explain why the format string must match the arguments.

## printf and format specifiers

`printf` writes formatted text to standard output. The first argument is the **format string**; each `%` code in it is replaced by the next argument.

| Specifier | Type | Example output |
|-----------|------|----------------|
| `%d` | `int` | `42` |
| `%u` | `unsigned int` | `42` |
| `%ld` / `%lld` | `long` / `long long` | `9000000000` |
| `%f` | `double` | `3.141593` |
| `%c` | `char` | `A` |
| `%s` | string (`char *`) | `hello` |
| `%x` | `unsigned int` in hexadecimal | `2a` |
| `%p` | a pointer | `0x7ffd...` |
| `%zu` | `size_t` | `8` |
| `%%` | a literal percent sign | `%` |

```c
#include <stdio.h>

int main(void) {
    int items = 3;
    double price = 49.5;
    char code = 'K';
    const char *name = "notebook";

    printf("%d x %s (code %c) at %.2f each\n", items, name, code, price);
    printf("Total: %.2f\n", items * price);
    printf("In hex: %x, discount: 10%%\n", 255);
    return 0;
}
```

```text
3 x notebook (code K) at 49.50 each
Total: 148.50
In hex: ff, discount: 10%
```

## Width, precision and alignment

Between `%` and the letter you can add a **width** (minimum characters), a **precision** (decimals for `%f`, maximum characters for `%s`) and a `-` flag for left alignment. A `0` flag pads numbers with zeros.

```c
#include <stdio.h>

int main(void) {
    printf("[%5d]\n", 42);
    printf("[%-5d]\n", 42);
    printf("[%05d]\n", 42);
    printf("[%8.3f]\n", 3.14159);
    printf("[%-8s]\n", "ab");
    printf("[%.3s]\n", "abcdef");
    return 0;
}
```

```text
[   42]
[42   ]
[00042]
[   3.142]
[ab      ]
[abc]
```

This is how you make neat tables:

```c
#include <stdio.h>

int main(void) {
    printf("%-10s %6s\n", "Item", "Price");
    printf("%-10s %6.2f\n", "Pen", 12.5);
    printf("%-10s %6.2f\n", "Notebook", 80.0);
    return 0;
}
```

```text
Item        Price
Pen         12.50
Notebook    80.00
```

## Escape sequences

| Sequence | Meaning |
|----------|---------|
| `\n` | new line |
| `\t` | tab |
| `\\` | a backslash |
| `\"` | a double quote |
| `\'` | a single quote |
| `\0` | the null character, which ends a string |

## The format must match the arguments

`printf` cannot check at run time that you passed what the format promises. If the types or the number of arguments are wrong, the behaviour is undefined: you may see garbage or crash. With `-Wall` the compiler checks constant format strings and warns, which is one more reason to keep warnings on.

Never pass text that came from a user as the format string. Use `printf("%s", text)`, not `printf(text)`: if `text` contains `%` codes, `printf(text)` reads arguments that do not exist. This is a well-known security flaw called a **format string vulnerability**.

## Common mistakes

- **`%d` with a `double`.** It prints nonsense. Use `%f`.
- **`%f` with an `int`.** The same problem in the other direction.
- **Missing `\n`.** The next output continues on the same line, and the shell prompt may appear mid-line.
- **Too few arguments.** `printf("%d %d\n", 1);` is undefined.

## Key points

- Match every specifier to the type of its argument.
- Width, precision and `-` give aligned output.
- Always print user-supplied text with `"%s"`.
