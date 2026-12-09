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
