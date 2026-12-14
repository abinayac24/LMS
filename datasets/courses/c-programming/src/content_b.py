"""C Programming, modules 6 to 10."""


def L(title: str, minutes: int, body: str) -> dict:
    return {"title": title, "minutes": minutes, "body": body}


M6_L1 = r'''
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
'''

M6_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- read numbers with `scanf` and check that it succeeded,
- read a whole line safely with `fgets`,
- remove the trailing newline,
- convert text to a number with validation using `strtol`.

## Reading numbers with scanf

`scanf` reads formatted input. It needs the **address** of the variable, written with `&`, because it must store the value there. It returns the number of items it successfully read, and you must check that.

```c
#include <stdio.h>

int main(void) {
    int age;
    printf("Enter your age: ");
    if (scanf("%d", &age) != 1) {
        printf("That was not a number.\n");
        return 1;
    }
    printf("Next year you will be %d.\n", age + 1);
    return 0;
}
```

If the user types `19`:

```text
Enter your age: 19
Next year you will be 20.
```

If the user types `abc`, `scanf` returns `0`, the program prints `That was not a number.` and ends. Without the check, `age` would stay uninitialised.

For `double` use `%lf` with `scanf` (not `%f`). For a single character use `" %c"` with a leading space, which skips the new line left by earlier input.

## The danger of scanf with %s

`scanf("%s", name)` stops only at white space. If the user types more characters than `name` can hold, the extra characters overwrite other memory. This is a **buffer overflow** (module 11). If you must use `%s`, give a width one smaller than the array:

```c
char name[20];
scanf("%19s", name);    // at most 19 characters plus the terminating zero
```

It also stops at the first space, so `Asha Verma` would read only `Asha`.

## Reading a line with fgets

`fgets(buffer, size, stream)` reads at most `size - 1` characters, always adds the terminating zero, and keeps the newline if there was room. It is the safe way to read text.

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char name[40];
    printf("Your full name: ");
    if (fgets(name, sizeof name, stdin) == NULL) {
        printf("No input.\n");
        return 1;
    }
    name[strcspn(name, "\n")] = '\0';    // remove the newline, if present
    printf("Hello, %s!\n", name);
    return 0;
}
```

If the user types `Asha Verma`:

```text
Your full name: Asha Verma
Hello, Asha Verma!
```

`strcspn(name, "\n")` returns the position of the first newline, or the length of the string if there is none, so the assignment is correct in both cases.

## Converting text to numbers safely

A robust approach reads a line with `fgets` and converts it with `strtol`, which reports where parsing stopped.

```c
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    char line[32];
    printf("Enter a whole number: ");
    if (fgets(line, sizeof line, stdin) == NULL) {
        return 1;
    }

    char *end;
    errno = 0;
    long value = strtol(line, &end, 10);
    if (end == line || errno != 0 || (*end != '\n' && *end != '\0')) {
        printf("Invalid number.\n");
        return 1;
    }
    printf("Double is %ld\n", value * 2);
    return 0;
}
```

Input `21` gives `Double is 42`; input `21x` gives `Invalid number.`.

## Mixing scanf and fgets

`scanf("%d", &n)` leaves the newline in the input. A following `fgets` then reads an empty line. Prefer one style: read every line with `fgets` and convert it yourself.

## Common mistakes

- **Forgetting `&`** in `scanf("%d", age)`. It stores into a random address.
- **Not checking the return value** of `scanf`.
- **Using `gets`.** It cannot limit input and was removed from the language in C11. Never use it.
- **Leaving the newline in the string** after `fgets`, which then prints an extra blank line or breaks comparisons.

## Key points

- Check what `scanf` returns, and give `%s` a width.
- `fgets` plus `strcspn` reads a line safely.
- `strtol` converts text to a number and tells you whether the whole text was valid.
'''

M6_EX = r'''
## Exercises

### Exercise 1: a receipt
Print a receipt with three items in aligned columns and a total, using width and precision.

### Exercise 2: rectangle area
Read the width and height as `double` values, check that both reads succeeded, and print the area with two decimals.

### Exercise 3: greeting
Read a full name with `fgets`, remove the newline and print `Welcome, <name>`.

### Exercise 4: temperature
Read a temperature in Celsius and print it in Fahrenheit using `F = C * 9 / 5 + 32`, formatted `25.0 C = 77.0 F`.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    printf("%-12s %8s\n", "Item", "Price");
    printf("%-12s %8.2f\n", "Pencil", 5.0);
    printf("%-12s %8.2f\n", "Notebook", 45.5);
    printf("%-12s %8.2f\n", "Eraser", 3.25);
    printf("%-12s %8.2f\n", "Total", 5.0 + 45.5 + 3.25);
    return 0;
}
```

```text
Item            Price
Pencil           5.00
Notebook        45.50
Eraser           3.25
Total           53.75
```

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    double width, height;
    printf("Width and height: ");
    if (scanf("%lf %lf", &width, &height) != 2) {
        printf("Invalid input.\n");
        return 1;
    }
    printf("Area: %.2f\n", width * height);
    return 0;
}
```

Input `4.5 2` prints `Area: 9.00`.

**Exercise 3.**

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char name[50];
    printf("Name: ");
    if (fgets(name, sizeof name, stdin) == NULL) {
        return 1;
    }
    name[strcspn(name, "\n")] = '\0';
    printf("Welcome, %s\n", name);
    return 0;
}
```

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    double c;
    printf("Celsius: ");
    if (scanf("%lf", &c) != 1) {
        return 1;
    }
    printf("%.1f C = %.1f F\n", c, c * 9 / 5 + 32);
    return 0;
}
```

Input `25` prints `25.0 C = 77.0 F`. Note `c * 9 / 5` is done in floating point because `c` is a `double`.
'''

M6_QZ = r'''
## Questions

1. Which format specifier prints a `double`, and which prints a `size_t`?
2. What does `%-8s` do?
3. Why does `scanf` need `&age`?
4. Why is `gets` never used?
5. What does `strcspn(line, "\n")` return when `line` contains no newline?
6. Why is `printf(user_text)` dangerous?

## Answers

1. `%f` (with `%.2f` and so on to control decimals) and `%zu`.
2. It prints a string left-aligned in a field at least 8 characters wide.
3. It must store the value into the variable, so it needs the variable's address.
4. It has no way to limit how much it reads, so it can overflow the buffer. It was removed in C11.
5. The length of the string, so assigning `'\0'` there is harmless.
6. If the text contains `%` codes, `printf` reads arguments that were never passed, which can leak memory or crash the program.
'''

M7_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- write `if`, `else if` and `else` statements,
- build conditions with relational and logical operators,
- nest conditions and avoid the dangling `else`,
- always use braces.

## The if statement

A condition is any expression; zero is false and non-zero is true. The body runs only when the condition is true.

```c
#include <stdio.h>

int main(void) {
    int marks = 72;

    if (marks >= 40) {
        printf("Pass\n");
    } else {
        printf("Fail\n");
    }
    return 0;
}
```

```text
Pass
```

## A chain of conditions

Use `else if` when there are several mutually exclusive cases. The first true condition wins and the rest are skipped, so order matters.

```c
#include <stdio.h>

int main(void) {
    int marks = 72;
    char grade;

    if (marks >= 90) {
        grade = 'A';
    } else if (marks >= 75) {
        grade = 'B';
    } else if (marks >= 60) {
        grade = 'C';
    } else if (marks >= 40) {
        grade = 'D';
    } else {
        grade = 'F';
    }
    printf("Marks %d -> grade %c\n", marks, grade);
    return 0;
}
```

```text
Marks 72 -> grade C
```

Because the conditions are tested from the top, `marks >= 60` does not need to say `marks < 75`: that case was already handled above.

## Combining conditions

```c
#include <stdio.h>

int main(void) {
    int age = 17;
    int has_permission = 1;

    if (age >= 18 || (age >= 16 && has_permission)) {
        printf("May enter\n");
    } else {
        printf("May not enter\n");
    }
    return 0;
}
```

```text
May enter
```

To test a range write both ends: `if (n >= 1 && n <= 10)`.

## Always use braces

C lets you omit the braces for a single statement, and that invites a classic bug:

```c
if (balance < 0)
    printf("Overdrawn\n");
    printf("Contact the bank\n");   // runs ALWAYS, despite the indentation
```

Indentation means nothing to the compiler. With braces the intent is explicit and adding a second statement later is safe.

## Nested conditions and the dangling else

An `else` belongs to the nearest unmatched `if`. Braces remove any doubt:

```c
if (a > 0) {
    if (b > 0) {
        printf("both positive\n");
    } else {
        printf("a positive, b not\n");
    }
}
```

## Common mistakes

- **`=` instead of `==`.** `if (n = 0)` assigns and is always false.
- **A stray semicolon.** `if (x > 5);` ends the `if` immediately, and the following block always runs.
- **Comparing strings with `==`.** It compares addresses, not text. Use `strcmp` (module 11).
- **Wrong order of a chain.** Testing `marks >= 40` before `marks >= 90` would give every passing student a D.

## Key points

- Zero is false; non-zero is true.
- The first true branch of an `if`/`else if` chain runs.
- Use braces every time.
'''

M7_L2 = r'''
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
'''

M7_EX = r'''
## Exercises

### Exercise 1: sign
Read an integer and print whether it is positive, negative or zero.

### Exercise 2: leap year
Print whether a year is a leap year: divisible by 4, except century years, which must be divisible by 400.

### Exercise 3: simple calculator
Read two numbers and an operator (`+ - * /`) and print the result with a `switch`. Refuse division by zero.

### Exercise 4: largest of three
Find the largest of three integers using `if` statements only.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    int n;
    if (scanf("%d", &n) != 1) {
        return 1;
    }
    if (n > 0) {
        printf("positive\n");
    } else if (n < 0) {
        printf("negative\n");
    } else {
        printf("zero\n");
    }
    return 0;
}
```

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    int year;
    if (scanf("%d", &year) != 1) {
        return 1;
    }
    if ((year % 4 == 0 && year % 100 != 0) || year % 400 == 0) {
        printf("%d is a leap year\n", year);
    } else {
        printf("%d is not a leap year\n", year);
    }
    return 0;
}
```

Input `2000` prints `2000 is a leap year`; `1900` prints `1900 is not a leap year`.

**Exercise 3.**

```c
#include <stdio.h>

int main(void) {
    double a, b;
    char op;
    if (scanf("%lf %c %lf", &a, &op, &b) != 3) {
        printf("Invalid input.\n");
        return 1;
    }
    switch (op) {
    case '+':
        printf("%.2f\n", a + b);
        break;
    case '-':
        printf("%.2f\n", a - b);
        break;
    case '*':
        printf("%.2f\n", a * b);
        break;
    case '/':
        if (b == 0) {
            printf("Cannot divide by zero.\n");
        } else {
            printf("%.2f\n", a / b);
        }
        break;
    default:
        printf("Unknown operator.\n");
        break;
    }
    return 0;
}
```

Input `7 / 2` prints `3.50`.

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    int a = 14, b = 31, c = 9;
    int largest = a;
    if (b > largest) {
        largest = b;
    }
    if (c > largest) {
        largest = c;
    }
    printf("Largest: %d\n", largest);
    return 0;
}
```

```text
Largest: 31
```
'''

M7_QZ = r'''
## Questions

1. Which values count as false in a C condition?
2. What is wrong with `if (x > 5);`?
3. What happens in a `switch` when a `case` has no `break`?
4. Can you `switch` on a string?
5. What does `(a > b) ? a : b` produce?
6. Why is `if (name == "Ravi")` wrong for strings?

## Answers

1. Only zero (including `0.0`, `'\0'` and a null pointer). Everything else is true.
2. The semicolon is an empty body, so the following block always runs.
3. Execution continues into the next case (fall-through).
4. No. The expression must be an integer type, including `char` and `enum`.
5. The larger of `a` and `b`.
6. `==` compares the two addresses, not the characters. Use `strcmp`.
'''

M8_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- write `while`, `do-while` and `for` loops,
- choose the right loop for a task,
- avoid infinite loops and off-by-one errors,
- accumulate totals and count items with loops.

## while

A `while` loop tests its condition **before** each pass. If the condition starts false, the body never runs.

```c
#include <stdio.h>

int main(void) {
    int n = 1;
    while (n <= 5) {
        printf("%d ", n);
        n++;
    }
    printf("\n");
    return 0;
}
```

```text
1 2 3 4 5
```

A loop needs three things: a starting value, a condition, and a change that moves towards ending. If the change is missing, the loop never stops.

## for

A `for` loop puts the three parts in one line: `for (start; condition; update)`. It is the usual choice when you know how many times to repeat.

```c
#include <stdio.h>

int main(void) {
    int sum = 0;
    for (int i = 1; i <= 10; i++) {
        sum += i;
    }
    printf("Sum of 1..10 = %d\n", sum);
    return 0;
}
```

```text
Sum of 1..10 = 55
```

The variable `i` declared in the loop header exists only inside the loop (C99 and later).

## do-while

A `do-while` loop tests **after** the body, so the body always runs at least once. It suits menus and input validation.

```c
#include <stdio.h>

int main(void) {
    int n;
    do {
        printf("Enter a number from 1 to 10: ");
        if (scanf("%d", &n) != 1) {
            return 1;
        }
    } while (n < 1 || n > 10);
    printf("You chose %d\n", n);
    return 0;
}
```

If the user types `0`, then `15`, then `4`, the prompt is shown three times (each typed answer ends with Enter, so each prompt appears on its own line) and the program finishes with:

```text
You chose 4
```

## Choosing a loop

| Situation | Loop |
|-----------|------|
| Known number of repetitions, counting | `for` |
| Repeat while something is true, maybe zero times | `while` |
| Must run at least once | `do-while` |

## Counting down, and steps

```c
#include <stdio.h>

int main(void) {
    for (int i = 10; i > 0; i -= 3) {
        printf("%d ", i);
    }
    printf("\n");
    return 0;
}
```

```text
10 7 4 1
```

## Off-by-one errors

The most frequent loop mistake is running one time too many or too few. For `n` items numbered from 0, the correct pattern is `for (int i = 0; i < n; i++)`. Using `<=` would process `n + 1` items, one past the end. Say the first and last values aloud to check: "from 0 up to but not including n".

## Common mistakes

- **Infinite loop.** A forgotten update: `while (n <= 5) { printf(...); }`. Stop a runaway program with Ctrl+C.
- **A semicolon after the header.** `for (...);` makes the body empty.
- **Changing the loop variable inside the body** in a way that skips the end condition.
- **Using a floating-point loop counter.** `for (double x = 0; x != 1; x += 0.1)` may never hit exactly 1.

## Key points

- `for` counts, `while` tests first, `do-while` runs at least once.
- Every loop needs a start, a condition and a change that reaches the end.
- Use `i < n` for zero-based counting.
'''

M8_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- leave a loop early with `break` and skip a pass with `continue`,
- write nested loops and predict how often the inner body runs,
- print patterns and tables with nested loops,
- implement common loop patterns: totals, counting, finding a maximum, search.

## break and continue

`break` leaves the loop completely. `continue` skips the rest of this pass and goes to the next one.

```c
#include <stdio.h>

int main(void) {
    for (int i = 1; i <= 10; i++) {
        if (i % 2 == 0) {
            continue;       // skip even numbers
        }
        if (i > 7) {
            break;          // stop after 7
        }
        printf("%d ", i);
    }
    printf("\n");
    return 0;
}
```

```text
1 3 5 7
```

In a `for` loop `continue` still runs the update step (`i++`). In a `while` loop be careful: if the update is at the end of the body, `continue` would skip it and loop forever.

## A search with break

```c
#include <stdio.h>

int main(void) {
    int values[] = {4, 9, 15, 22, 31};
    int count = (int)(sizeof values / sizeof values[0]);
    int target = 22;
    int found_at = -1;

    for (int i = 0; i < count; i++) {
        if (values[i] == target) {
            found_at = i;
            break;
        }
    }
    if (found_at >= 0) {
        printf("%d found at index %d\n", target, found_at);
    } else {
        printf("%d not found\n", target);
    }
    return 0;
}
```

```text
22 found at index 3
```

## Nested loops

An inner loop runs completely for every pass of the outer loop. With 3 outer and 4 inner passes, the inner body runs 12 times.

```c
#include <stdio.h>

int main(void) {
    for (int row = 1; row <= 4; row++) {
        for (int col = 1; col <= row; col++) {
            printf("* ");
        }
        printf("\n");
    }
    return 0;
}
```

```text
*
* *
* * *
* * * *
```

A multiplication table:

```c
#include <stdio.h>

int main(void) {
    for (int i = 1; i <= 3; i++) {
        for (int j = 1; j <= 5; j++) {
            printf("%4d", i * j);
        }
        printf("\n");
    }
    return 0;
}
```

```text
   1   2   3   4   5
   2   4   6   8  10
   3   6   9  12  15
```

`break` leaves only the **innermost** loop. To leave several loops, use a flag variable or move the loops into a function and `return`.

## Standard loop patterns

| Pattern | Idea |
|---------|------|
| Total | start `sum = 0`, add each value |
| Count | start `count = 0`, add 1 when a condition holds |
| Maximum | start with the first value, replace when a larger one is seen |
| Search | stop with `break` when found, remember the position |

```c
#include <stdio.h>

int main(void) {
    int marks[] = {56, 78, 91, 45, 67};
    int n = (int)(sizeof marks / sizeof marks[0]);
    int total = 0, passed = 0, best = marks[0];

    for (int i = 0; i < n; i++) {
        total += marks[i];
        if (marks[i] >= 50) {
            passed++;
        }
        if (marks[i] > best) {
            best = marks[i];
        }
    }
    printf("Total %d, average %.1f, passed %d, best %d\n", total, (double)total / n, passed, best);
    return 0;
}
```

```text
Total 337, average 67.4, passed 4, best 91
```

## Common mistakes

- **Starting the maximum at 0.** It fails when all values are negative. Start with the first element.
- **`break` in a nested loop** that only leaves the inner loop.
- **Integer division in the average.** Cast to `double` first.
- **Modifying the array size** inside the loop that walks it.

## Key points

- `break` exits the loop; `continue` goes to the next pass.
- A nested loop's inner body runs outer times inner times.
- Total, count, maximum and search are the building blocks of most loops.
'''

M8_EX = r'''
## Exercises

### Exercise 1: sum of digits
Read a positive integer and print the sum of its digits.

### Exercise 2: factorial
Print `n!` for `n = 10` using a `for` loop. Use `unsigned long long`.

### Exercise 3: prime check
Read an integer greater than 1 and print whether it is prime.

### Exercise 4: reverse triangle
Print a right-aligned triangle of stars with five rows.

### Exercise 5: Fibonacci
Print the first ten Fibonacci numbers.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    unsigned int n = 4829;
    unsigned int sum = 0;
    while (n > 0) {
        sum += n % 10;
        n /= 10;
    }
    printf("Digit sum: %u\n", sum);
    return 0;
}
```

```text
Digit sum: 23
```

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    unsigned long long result = 1;
    for (int i = 2; i <= 10; i++) {
        result *= (unsigned long long)i;
    }
    printf("10! = %llu\n", result);
    return 0;
}
```

```text
10! = 3628800
```

**Exercise 3.** Test divisors only up to the square root.

```c
#include <stdio.h>

int main(void) {
    int n = 29;
    int prime = (n > 1);
    for (int d = 2; d * d <= n; d++) {
        if (n % d == 0) {
            prime = 0;
            break;
        }
    }
    printf("%d is %s\n", n, prime ? "prime" : "not prime");
    return 0;
}
```

```text
29 is prime
```

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    for (int row = 1; row <= 5; row++) {
        for (int space = 0; space < 5 - row; space++) {
            printf(" ");
        }
        for (int star = 0; star < row; star++) {
            printf("*");
        }
        printf("\n");
    }
    return 0;
}
```

```text
    *
   **
  ***
 ****
*****
```

**Exercise 5.**

```c
#include <stdio.h>

int main(void) {
    int a = 0, b = 1;
    for (int i = 0; i < 10; i++) {
        printf("%d ", a);
        int next = a + b;
        a = b;
        b = next;
    }
    printf("\n");
    return 0;
}
```

```text
0 1 1 2 3 5 8 13 21 34
```
'''

M8_QZ = r'''
## Questions

1. Which loop always runs its body at least once?
2. What are the three parts in a `for` header?
3. What is the difference between `break` and `continue`?
4. How many times does the inner body run in two nested loops of 3 and 4 passes?
5. Why start a "maximum" search with the first element rather than 0?
6. What is an off-by-one error? Give an example.

## Answers

1. `do-while`.
2. The initialisation, the condition and the update.
3. `break` ends the loop; `continue` skips to the next pass.
4. 12 times.
5. If all values are negative, 0 would wrongly stay as the maximum.
6. Running one pass too many or too few, for example `i <= n` instead of `i < n` when walking `n` elements, which touches one element past the end.
'''

M9_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- define and call a function with parameters and a return value,
- declare a function with a prototype before it is used,
- explain pass by value,
- write functions that return nothing (`void`).

## Why functions

A **function** is a named, reusable block of code. Functions let you split a program into small pieces that you can write, test and understand one at a time, and they remove repeated code.

## Defining and calling

```c
#include <stdio.h>

int square(int n) {
    return n * n;
}

int main(void) {
    int a = square(5);
    printf("5 squared is %d\n", a);
    printf("9 squared is %d\n", square(9));
    return 0;
}
```

```text
5 squared is 25
9 squared is 81
```

A function definition has a **return type** (`int`), a **name** (`square`), a **parameter list** (`int n`) and a **body**. The caller supplies **arguments**; each argument is copied into the matching parameter.

## Prototypes

C reads a file from top to bottom, and a function must be known before it is called. Either define it above `main`, or put a **prototype** (a declaration without a body) at the top and the definition below:

```c
#include <stdio.h>

double average(int a, int b);     // prototype

int main(void) {
    printf("Average: %.1f\n", average(7, 10));
    return 0;
}

double average(int a, int b) {
    return (a + b) / 2.0;
}
```

```text
Average: 8.5
```

Prototypes are how functions in different files are shared (module 16).

## void functions and no parameters

A function that returns nothing uses `void`. Write `(void)` for an empty parameter list; in C, `()` means "unspecified arguments", which disables checking.

```c
#include <stdio.h>

void print_line(char symbol, int length) {
    for (int i = 0; i < length; i++) {
        putchar(symbol);
    }
    putchar('\n');
}

int main(void) {
    print_line('=', 20);
    printf("Report\n");
    print_line('=', 20);
    return 0;
}
```

```text
====================
Report
====================
```

## Pass by value

Arguments are **copied**. Changing a parameter inside the function does not change the caller's variable.

```c
#include <stdio.h>

void try_to_change(int n) {
    n = 99;
    printf("inside the function n is %d\n", n);
}

int main(void) {
    int x = 5;
    try_to_change(x);
    printf("x is still %d\n", x);
    return 0;
}
```

```text
inside the function n is 99
x is still 5
```

To let a function change the caller's variable, pass its address (module 12).

## Return values

A function can return only one value. A non-`void` function must return on every path. Reaching the closing brace of a non-`void` function and then using the result is undefined behaviour (except in `main`, which returns 0 automatically).

## Common mistakes

- **Calling a function before it is declared.** Add a prototype.
- **Ignoring the return value** of a function that reports errors.
- **Expecting a parameter change to reach the caller.**
- **Missing `return`** on one branch of an `if`.

## Key points

- A function has a return type, name, parameters and body; the prototype is its declaration.
- Arguments are passed by value.
- Use `void` for no return value and `(void)` for no parameters.
'''

M9_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain local, global and `static` variables and their lifetime,
- write a recursive function with a base case,
- compare recursion and loops,
- recognise the risk of stack overflow.

## Scope and lifetime

**Scope** is where a name can be used; **lifetime** is how long the storage exists.

| Kind | Declared | Scope | Lifetime |
|------|----------|-------|----------|
| Local (automatic) | inside a function or block | that block | until the block ends |
| Parameter | in the function header | the function | until the function returns |
| Global | outside every function | the rest of the file | the whole run |
| `static` local | inside a function with `static` | that function | the whole run |

Prefer local variables. Globals can be changed from anywhere, which makes programs hard to understand and to test.

## static local variables

A `static` local keeps its value between calls.

```c
#include <stdio.h>

int next_ticket(void) {
    static int last = 0;     // initialised once
    last++;
    return last;
}

int main(void) {
    int first = next_ticket();
    int second = next_ticket();
    int third = next_ticket();
    printf("%d %d %d\n", first, second, third);
    return 0;
}
```

```text
1 2 3
```

Each call is stored on its own line on purpose. The order in which the arguments of one `printf` are evaluated is unspecified, so `printf("%d %d", next_ticket(), next_ticket())` could print `2 1`.

## Recursion

A **recursive** function calls itself. It needs a **base case** that stops the recursion and a step that moves towards it.

```c
#include <stdio.h>

unsigned long long factorial(unsigned int n) {
    if (n <= 1) {
        return 1;                       // base case
    }
    return n * factorial(n - 1);        // smaller problem
}

int main(void) {
    printf("5! = %llu\n", factorial(5));
    printf("10! = %llu\n", factorial(10));
    return 0;
}
```

```text
5! = 120
10! = 3628800
```

Tracing `factorial(3)`: it waits for `factorial(2)`, which waits for `factorial(1)`, which returns 1; then 2 * 1 = 2, then 3 * 2 = 6.

Another classic is the greatest common divisor:

```c
#include <stdio.h>

int gcd(int a, int b) {
    if (b == 0) {
        return a;
    }
    return gcd(b, a % b);
}

int main(void) {
    printf("gcd(48, 18) = %d\n", gcd(48, 18));
    return 0;
}
```

```text
gcd(48, 18) = 6
```

## The cost of recursion

Every call uses a **stack frame** for its parameters and locals. A missing base case, or a very deep recursion, uses up the stack and the program crashes with a **stack overflow**. A loop does not have this limit. Use recursion when the problem is naturally recursive (trees, divide and conquer) and a loop when it is a simple repetition.

## Common mistakes

- **No base case**, or one that is never reached (for example `factorial(-1)` with a signed type).
- **Using a global to pass data** that a parameter could carry.
- **Assuming a local variable survives** after its function returns.
- **Returning the address of a local variable**, which dangles (module 12).

## Key points

- Locals live in their block; `static` locals live for the whole run.
- A recursive function needs a base case and progress towards it.
- Deep recursion can overflow the stack; loops cannot.
'''

M9_EX = r'''
## Exercises

### Exercise 1: maximum function
Write `int max_of(int a, int b)` and use it to find the largest of three numbers.

### Exercise 2: is_prime
Write `int is_prime(int n)` returning 1 or 0, and print all primes up to 30.

### Exercise 3: power
Write a recursive `long power(int base, unsigned int exp)`.

### Exercise 4: counter
Write a function using a `static` local that returns how many times it has been called.

### Exercise 5: digits
Write a recursive function `int count_digits(unsigned int n)`.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int max_of(int a, int b) {
    return (a > b) ? a : b;
}

int main(void) {
    printf("%d\n", max_of(max_of(12, 40), 25));
    return 0;
}
```

```text
40
```

**Exercise 2.**

```c
#include <stdio.h>

int is_prime(int n) {
    if (n < 2) {
        return 0;
    }
    for (int d = 2; d * d <= n; d++) {
        if (n % d == 0) {
            return 0;
        }
    }
    return 1;
}

int main(void) {
    for (int i = 1; i <= 30; i++) {
        if (is_prime(i)) {
            printf("%d ", i);
        }
    }
    printf("\n");
    return 0;
}
```

```text
2 3 5 7 11 13 17 19 23 29
```

**Exercise 3.**

```c
#include <stdio.h>

long power(int base, unsigned int exp) {
    if (exp == 0) {
        return 1;
    }
    return base * power(base, exp - 1);
}

int main(void) {
    printf("2^10 = %ld\n", power(2, 10));
    return 0;
}
```

```text
2^10 = 1024
```

**Exercise 4.**

```c
#include <stdio.h>

int calls(void) {
    static int count = 0;
    return ++count;
}

int main(void) {
    calls();
    calls();
    printf("Third call returns %d\n", calls());
    return 0;
}
```

```text
Third call returns 3
```

**Exercise 5.**

```c
#include <stdio.h>

int count_digits(unsigned int n) {
    if (n < 10) {
        return 1;
    }
    return 1 + count_digits(n / 10);
}

int main(void) {
    printf("%d\n", count_digits(90210));
    return 0;
}
```

```text
5
```
'''

M9_QZ = r'''
## Questions

1. What is a function prototype for?
2. What does "pass by value" mean?
3. What is the difference between a local variable and a `static` local variable?
4. What two things does a recursive function need?
5. What can happen if a recursive function has no base case?
6. Why write `int main(void)` rather than `int main()`?

## Answers

1. It declares the function's name, return type and parameters so it can be called before its definition.
2. The argument's value is copied into the parameter, so the function cannot change the caller's variable.
3. A local is created on each call and destroyed on return; a `static` local keeps its value for the whole run.
4. A base case that stops the recursion and a step that moves towards it.
5. It calls itself until the stack is exhausted and the program crashes (stack overflow).
6. `(void)` states that there are no parameters, so the compiler checks calls; `()` leaves the parameters unspecified.
'''

M10_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- declare, initialise and index an array,
- explain how an array is stored in memory,
- compute the number of elements with `sizeof`,
- explain why an out-of-range index is dangerous.

## What is an array

An **array** is a fixed number of values of the same type stored one after another in memory. Each value is an **element**, reached by an **index** that starts at **0**.

![An array of five ints stored in consecutive memory cells](../../files/img/array-memory.png)

```c
#include <stdio.h>

int main(void) {
    int marks[5] = {10, 20, 30, 40, 50};

    printf("First: %d\n", marks[0]);
    printf("Last: %d\n", marks[4]);

    marks[2] = 35;
    printf("Changed third: %d\n", marks[2]);
    return 0;
}
```

```text
First: 10
Last: 50
Changed third: 35
```

An array of size `n` has valid indices `0` to `n - 1`.

## Initialisation

```c
int a[5] = {1, 2, 3, 4, 5};     // all given
int b[] = {7, 8, 9};            // size 3 deduced
int c[5] = {1, 2};              // 1 2 0 0 0: the rest become zero
int d[5] = {0};                 // all zero
int e[5];                       // NOT initialised: garbage values
```

A local array without an initialiser contains leftover values, just like a local variable.

## Walking an array

```c
#include <stdio.h>

int main(void) {
    int scores[] = {72, 88, 65, 91};
    size_t count = sizeof scores / sizeof scores[0];
    int total = 0;

    for (size_t i = 0; i < count; i++) {
        total += scores[i];
    }
    printf("Elements: %zu, total: %d, average: %.2f\n", count, total, (double)total / (double)count);
    return 0;
}
```

```text
Elements: 4, total: 316, average: 79.00
```

`sizeof scores` is the total bytes (16), `sizeof scores[0]` the bytes of one element (4), so the division gives the element count. This works only where the compiler knows the array's real size, not inside a function that received it as a parameter (see the next lesson).

## Arrays in memory

Elements are consecutive, so element `i` is at the start address plus `i * sizeof(element)`. That is why indexing is fast, and also why C does no checking: `marks[100]` is simply another address.

## Out-of-bounds access

```c
int marks[5] = {10, 20, 30, 40, 50};
marks[5] = 60;      // WRONG: index 5 is one past the end
```

Writing outside the array overwrites whatever lies next to it: another variable, a return address, or unmapped memory. Reading outside returns garbage. Both are **undefined behaviour**, and the program may appear to work. This is the cause of many real-world security vulnerabilities (**buffer overflow**). You, not the compiler, must keep every index in range.

## Common mistakes

- **Using `<= size` in the loop**, reading one element too many.
- **Thinking the first index is 1.**
- **Using an index that comes from user input without checking** `0 <= i && i < size`.
- **Assigning one array to another** with `=`. It is not allowed; copy element by element or use `memcpy`.

## Key points

- Indices run from 0 to size - 1.
- `sizeof array / sizeof array[0]` gives the element count where the array is visible.
- C does not check bounds: staying inside the array is your job.
'''

M10_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- pass an array to a function together with its length,
- explain why an array parameter is really a pointer,
- use two-dimensional arrays,
- sort and search an array with simple algorithms.

## Arrays and functions

When you pass an array to a function, the function receives the **address of the first element**, not a copy. Two consequences:

1. the function can change the caller's elements,
2. the function does not know the length, so you must pass it.

```c
#include <stdio.h>

void print_array(const int values[], size_t n) {
    for (size_t i = 0; i < n; i++) {
        printf("%d ", values[i]);
    }
    printf("\n");
}

void double_all(int values[], size_t n) {
    for (size_t i = 0; i < n; i++) {
        values[i] *= 2;
    }
}

int main(void) {
    int data[] = {3, 6, 9};
    size_t n = sizeof data / sizeof data[0];

    print_array(data, n);
    double_all(data, n);
    print_array(data, n);
    return 0;
}
```

```text
3 6 9
6 12 18
```

`const int values[]` promises the function will not modify the array, and the compiler enforces it. Inside the function `sizeof values` would be the size of a pointer, not of the array, which is why `n` is passed.

## Two-dimensional arrays

A 2-D array is an array of arrays, stored row after row.

```c
#include <stdio.h>

int main(void) {
    int grid[2][3] = {
        {1, 2, 3},
        {4, 5, 6}
    };

    for (int r = 0; r < 2; r++) {
        for (int c = 0; c < 3; c++) {
            printf("%d ", grid[r][c]);
        }
        printf("\n");
    }
    printf("grid[1][2] = %d\n", grid[1][2]);
    return 0;
}
```

```text
1 2 3
4 5 6
grid[1][2] = 6
```

When passing a 2-D array to a function, every dimension except the first must be given: `void show(int g[][3], int rows)`.

## Bubble sort

Sorting arranges elements in order. Bubble sort repeatedly swaps neighbours that are out of order. It is simple and slow, so use it for learning; real programs use `qsort`.

```c
#include <stdio.h>

void bubble_sort(int a[], size_t n) {
    for (size_t pass = 0; pass + 1 < n; pass++) {
        for (size_t i = 0; i + 1 < n - pass; i++) {
            if (a[i] > a[i + 1]) {
                int tmp = a[i];
                a[i] = a[i + 1];
                a[i + 1] = tmp;
            }
        }
    }
}

int main(void) {
    int a[] = {42, 7, 19, 3, 25};
    size_t n = sizeof a / sizeof a[0];
    bubble_sort(a, n);
    for (size_t i = 0; i < n; i++) {
        printf("%d ", a[i]);
    }
    printf("\n");
    return 0;
}
```

```text
3 7 19 25 42
```

The conditions are written as `i + 1 < n` rather than `i < n - 1` so that an unsigned `n` of 0 cannot wrap around.

## Binary search

On a **sorted** array, binary search halves the range each step.

```c
#include <stdio.h>

int binary_search(const int a[], int n, int target) {
    int low = 0, high = n - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (a[mid] == target) {
            return mid;
        }
        if (a[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main(void) {
    int a[] = {3, 7, 19, 25, 42};
    printf("19 is at %d\n", binary_search(a, 5, 19));
    printf("8 is at %d\n", binary_search(a, 5, 8));
    return 0;
}
```

```text
19 is at 2
8 is at -1
```

`low + (high - low) / 2` avoids the overflow that `(low + high) / 2` can cause with very large indices.

## Common mistakes

- **Using `sizeof` on an array parameter** to get its length.
- **Forgetting to pass the length.**
- **Binary search on unsorted data.**
- **Declaring a huge local array.** Local arrays live on the stack; very large ones can overflow it. Use dynamic memory (module 14).

## Key points

- An array argument is passed as the address of its first element; always pass the length too.
- Use `const` for read-only array parameters.
- 2-D arrays are stored row by row; binary search needs sorted data.
'''

M10_EX = r'''
## Exercises

### Exercise 1: statistics
Given an array of eight integers, print the minimum, maximum and average.

### Exercise 2: reverse in place
Write `void reverse(int a[], size_t n)` that reverses an array, and test it.

### Exercise 3: count occurrences
Write `int count_value(const int a[], size_t n, int v)`.

### Exercise 4: matrix sum
Add two 2x2 matrices and print the result.

### Exercise 5: second largest
Find the second largest value of an array without sorting it.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    int a[] = {14, 3, 27, 9, 31, 8, 20, 6};
    size_t n = sizeof a / sizeof a[0];
    int min = a[0], max = a[0], total = 0;
    for (size_t i = 0; i < n; i++) {
        if (a[i] < min) {
            min = a[i];
        }
        if (a[i] > max) {
            max = a[i];
        }
        total += a[i];
    }
    printf("min %d, max %d, average %.2f\n", min, max, (double)total / (double)n);
    return 0;
}
```

```text
min 3, max 31, average 14.75
```

**Exercise 2.**

```c
#include <stdio.h>

void reverse(int a[], size_t n) {
    for (size_t i = 0; i < n / 2; i++) {
        int tmp = a[i];
        a[i] = a[n - 1 - i];
        a[n - 1 - i] = tmp;
    }
}

int main(void) {
    int a[] = {1, 2, 3, 4, 5};
    reverse(a, 5);
    for (int i = 0; i < 5; i++) {
        printf("%d ", a[i]);
    }
    printf("\n");
    return 0;
}
```

```text
5 4 3 2 1
```

**Exercise 3.**

```c
#include <stdio.h>

int count_value(const int a[], size_t n, int v) {
    int count = 0;
    for (size_t i = 0; i < n; i++) {
        if (a[i] == v) {
            count++;
        }
    }
    return count;
}

int main(void) {
    int a[] = {4, 2, 4, 4, 1};
    printf("%d\n", count_value(a, 5, 4));
    return 0;
}
```

```text
3
```

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    int a[2][2] = {{1, 2}, {3, 4}};
    int b[2][2] = {{10, 20}, {30, 40}};
    for (int r = 0; r < 2; r++) {
        for (int c = 0; c < 2; c++) {
            printf("%d ", a[r][c] + b[r][c]);
        }
        printf("\n");
    }
    return 0;
}
```

```text
11 22
33 44
```

**Exercise 5.** Track the largest and second largest in one pass:

```c
#include <stdio.h>

int main(void) {
    int a[] = {12, 45, 7, 45, 30};
    int first = a[0], second = a[0];
    int have_second = 0;
    for (int i = 1; i < 5; i++) {
        if (a[i] > first) {
            second = first;
            first = a[i];
            have_second = 1;
        } else if (a[i] < first && (!have_second || a[i] > second)) {
            second = a[i];
            have_second = 1;
        }
    }
    printf("second largest: %d\n", second);
    return 0;
}
```

```text
second largest: 30
```
'''

M10_QZ = r'''
## Questions

1. What are the valid indices of `int a[8]`?
2. What does `int a[5] = {1, 2};` store in `a[3]`?
3. Why must you pass the length when passing an array to a function?
4. What happens when you write to `a[8]` in `int a[8]`?
5. Can you copy an array with `b = a;`?
6. Why does binary search need a sorted array?

## Answers

1. 0 to 7.
2. 0. Elements without an initialiser are set to zero when at least one is given.
3. The function receives only a pointer to the first element, so it cannot know the size.
4. Undefined behaviour: it overwrites memory outside the array. This is a buffer overflow.
5. No. Copy element by element or with `memcpy`.
6. Each step discards half the range by comparing with the middle, which is only valid when the data is in order.
'''

MODULES = [
    {
        "n": 6,
        "title": "Input and Output",
        "description": "Format output with printf, read numbers and lines safely with scanf, fgets and strtol, and avoid the classic input mistakes.",
        "learn": [L("Formatted output with printf", 30, M6_L1), L("Reading input safely", 35, M6_L2)],
        "practice": L("Hands-on exercises: input and output", 40, M6_EX),
        "check": L("Knowledge check: input and output", 10, M6_QZ),
    },
    {
        "n": 7,
        "title": "Conditional Statements",
        "description": "Make decisions with if, else if, switch and the conditional operator.",
        "learn": [L("if, else if and else", 25, M7_L1), L("switch and the conditional operator", 25, M7_L2)],
        "practice": L("Hands-on exercises: decisions", 40, M7_EX),
        "check": L("Knowledge check: decisions", 10, M7_QZ),
    },
    {
        "n": 8,
        "title": "Loops and Iteration",
        "description": "Repeat work with while, do-while and for, control loops with break and continue, and use nested loops and common patterns.",
        "learn": [L("while, do-while and for loops", 30, M8_L1), L("break, continue, nested loops and patterns", 35, M8_L2)],
        "practice": L("Hands-on exercises: loops", 45, M8_EX),
        "check": L("Knowledge check: loops", 10, M8_QZ),
    },
    {
        "n": 9,
        "title": "Functions",
        "description": "Split programs into functions, understand parameters, scope and lifetime, and write recursive functions.",
        "learn": [L("Defining and calling functions", 30, M9_L1), L("Scope, static variables and recursion", 35, M9_L2)],
        "practice": L("Hands-on exercises: functions", 45, M9_EX),
        "check": L("Knowledge check: functions", 10, M9_QZ),
    },
    {
        "n": 10,
        "title": "Arrays",
        "description": "Store sequences of values in arrays, pass them to functions, use two-dimensional arrays, and sort and search.",
        "learn": [L("One-dimensional arrays", 30, M10_L1), L("Arrays, functions, sorting and searching", 40, M10_L2)],
        "practice": L("Hands-on exercises: arrays", 45, M10_EX),
        "check": L("Knowledge check: arrays", 10, M10_QZ),
    },
]
