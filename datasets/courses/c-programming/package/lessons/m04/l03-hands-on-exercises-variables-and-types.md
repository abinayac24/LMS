## Exercises

### Exercise 1: a student record
Declare variables for a student's initial (`char`), age (`int`), marks (`double`) and print them in the form `R, 19, 82.50`.

### Exercise 2: sizes
Print the size in bytes of `short`, `int`, `long`, `float` and `double` on your computer.

### Exercise 3: constant rate
Declare a `const double` called `tax_rate` with value `0.18` and an `int` `price` of `200`. Print the tax, to two decimal places.

### Exercise 4: swap
Given `int a = 3;` and `int b = 8;`, swap their values using a third variable and print both.

### Exercise 5: find the error
What is wrong with this fragment and how do you fix it?

```c
int count;
count = count + 1;
```

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    char initial = 'R';
    int age = 19;
    double marks = 82.5;
    printf("%c, %d, %.2f\n", initial, age, marks);
    return 0;
}
```

```text
R, 19, 82.50
```

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    printf("short : %zu\n", sizeof(short));
    printf("int   : %zu\n", sizeof(int));
    printf("long  : %zu\n", sizeof(long));
    printf("float : %zu\n", sizeof(float));
    printf("double: %zu\n", sizeof(double));
    return 0;
}
```

Typical output on 64-bit Linux or macOS is 2, 4, 8, 4, 8. On 64-bit Windows `long` is 4.

**Exercise 3.**

```c
#include <stdio.h>

int main(void) {
    const double tax_rate = 0.18;
    int price = 200;
    printf("Tax: %.2f\n", price * tax_rate);
    return 0;
}
```

```text
Tax: 36.00
```

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    int a = 3;
    int b = 8;
    int temp = a;
    a = b;
    b = temp;
    printf("a=%d b=%d\n", a, b);
    return 0;
}
```

```text
a=8 b=3
```

**Exercise 5.** `count` is read before it has a value, which is undefined behaviour. Initialise it: `int count = 0;`.
