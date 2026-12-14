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
