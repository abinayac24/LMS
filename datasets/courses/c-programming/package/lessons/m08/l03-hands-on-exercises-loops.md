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
