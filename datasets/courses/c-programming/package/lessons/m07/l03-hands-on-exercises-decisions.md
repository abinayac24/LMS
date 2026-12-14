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
