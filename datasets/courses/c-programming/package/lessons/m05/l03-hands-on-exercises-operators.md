## Exercises

### Exercise 1: average
Store the integers 18, 21 and 26 and print their average with two decimals. The correct answer is `21.67`.

### Exercise 2: even or odd
Print `1` if the number 17 is odd and `0` if it is even, using `%`.

### Exercise 3: predict
Work out the values printed:

```c
#include <stdio.h>

int main(void) {
    int a = 10, b = 3;
    printf("%d %d %d\n", a / b, a % b, a - b * 2);
    printf("%d %d\n", a > b && b > 5, a > b || b > 5);
    return 0;
}
```

### Exercise 4: minutes and seconds
Convert 3725 seconds into hours, minutes and seconds using `/` and `%`.

### Exercise 5: power of two
Use a shift to print `2` to the power of 10.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    int a = 18, b = 21, c = 26;
    double average = (a + b + c) / 3.0;
    printf("%.2f\n", average);
    return 0;
}
```

```text
21.67
```

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    int n = 17;
    printf("%d\n", n % 2);
    return 0;
}
```

```text
1
```

**Exercise 3.** `10 / 3` is `3`, `10 % 3` is `1`, `10 - 3 * 2` is `4`. The second line: `a > b && b > 5` is false (`0`), `a > b || b > 5` is true (`1`).

```text
3 1 4
0 1
```

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    int total = 3725;
    int hours = total / 3600;
    int minutes = (total % 3600) / 60;
    int seconds = total % 60;
    printf("%d h %d min %d s\n", hours, minutes, seconds);
    return 0;
}
```

```text
1 h 2 min 5 s
```

**Exercise 5.**

```c
#include <stdio.h>

int main(void) {
    printf("%d\n", 1 << 10);
    return 0;
}
```

```text
1024
```
