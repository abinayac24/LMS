## Learning objectives

By the end of this lesson you will be able to:

- declare and initialise variables,
- choose good variable names,
- explain what a variable is in memory,
- avoid reading a variable that has no value.

## A variable is a named piece of memory

A **variable** is a named location in memory that holds a value of one type. You must **declare** it before you use it. The declaration states the type and the name:

```c
#include <stdio.h>

int main(void) {
    int age = 19;            // declare and initialise
    double height = 1.72;    // a number with decimals
    char grade = 'A';        // one character, in single quotes

    printf("Age: %d\n", age);
    printf("Height: %.2f\n", height);
    printf("Grade: %c\n", grade);
    return 0;
}
```

```text
Age: 19
Height: 1.72
Grade: A
```

`%d`, `%.2f` and `%c` are *format specifiers*. They are explained fully in module 6. For now: `%d` prints an `int`, `%f` a `double`, `%c` a `char`.

## Declaration, definition and initialisation

- **Declaration**: tells the compiler the name and type.
- **Definition**: reserves the memory. For a local variable, the declaration is also the definition.
- **Initialisation**: gives the variable its first value. Do it on the same line.

You can declare several variables of one type on a line, but one per line is clearer:

```c
int width = 4;
int height = 5;
int area = width * height;   // 20
```

## Assignment

After declaring, change the value with `=`:

```c
#include <stdio.h>

int main(void) {
    int score = 10;
    score = 25;
    score = score + 5;
    printf("%d\n", score);
    return 0;
}
```

```text
30
```

Here `=` means "store the value on the right in the variable on the left". It is not the mathematical equals sign; comparison uses `==` (module 5).

## Naming rules and style

- Names may contain letters, digits and underscores and cannot start with a digit.
- Names are case-sensitive: `total` and `Total` are different variables.
- Keywords such as `int`, `return` and `while` cannot be names.
- Use lowercase words joined by underscores: `total_marks`, `student_count`.
- Pick names that say what the value means: `seconds_per_day` is better than `x`.

## Uninitialised variables

A local variable that you do not initialise contains an unpredictable leftover value. Reading it is undefined behaviour.

```c
int total;                 // no value yet
printf("%d\n", total);     // WRONG: undefined behaviour
```

The compiler may warn with `-Wall`, but it is not required to. Always give a variable a value when you declare it:

```c
int total = 0;
```

## Common mistakes

- **Using a variable before declaring it.** The compiler reports the name as undeclared.
- **Using `=` where you meant `==`.** This is explored in module 5.
- **Single and double quotes confused.** `'A'` is a character; `"A"` is a string of two bytes (`A` and the terminator).
- **Declaring two variables with the same name** in one scope.

## Key points

- A variable has a type, a name and a value, and lives in memory.
- Initialise every variable when you declare it.
- Choose clear lowercase names with underscores.
