## Exercises

### Exercise 1: a book record
Define `struct Book` with title (`char[30]`), pages (`int`) and price (`double`). Create one with an initialiser and print it.

### Exercise 2: longest book
Create an array of three books and print the title of the one with most pages.

### Exercise 3: update through a pointer
Write `void apply_discount(struct Book *b, double percent)` and apply 10% to a book that costs 200.

### Exercise 4: typedef and enum
Define an enumeration `Weekday` (MON to SUN) and a function returning `1` for SAT and SUN.

### Exercise 5: tagged union
Store either an integer or a short string in a tagged union and print it.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

struct Book {
    char title[30];
    int pages;
    double price;
};

int main(void) {
    struct Book b = {"C Basics", 320, 450.0};
    printf("%s, %d pages, %.2f\n", b.title, b.pages, b.price);
    return 0;
}
```

```text
C Basics, 320 pages, 450.00
```

**Exercise 2.**

```c
#include <stdio.h>

struct Book {
    char title[30];
    int pages;
    double price;
};

int main(void) {
    struct Book shelf[] = {
        {"Pointers", 210, 300.0},
        {"Algorithms", 540, 650.0},
        {"Debugging", 180, 250.0}
    };
    size_t longest = 0;
    for (size_t i = 1; i < 3; i++) {
        if (shelf[i].pages > shelf[longest].pages) {
            longest = i;
        }
    }
    printf("%s\n", shelf[longest].title);
    return 0;
}
```

```text
Algorithms
```

**Exercise 3.**

```c
#include <stdio.h>

struct Book {
    char title[30];
    int pages;
    double price;
};

void apply_discount(struct Book *b, double percent) {
    b->price -= b->price * percent / 100.0;
}

int main(void) {
    struct Book b = {"Notes", 100, 200.0};
    apply_discount(&b, 10.0);
    printf("%.2f\n", b.price);
    return 0;
}
```

```text
180.00
```

**Exercise 4.**

```c
#include <stdio.h>

typedef enum { MON, TUE, WED, THU, FRI, SAT, SUN } Weekday;

int is_weekend(Weekday d) {
    return d == SAT || d == SUN;
}

int main(void) {
    printf("%d %d\n", is_weekend(FRI), is_weekend(SUN));
    return 0;
}
```

```text
0 1
```

**Exercise 5.**

```c
#include <stdio.h>

enum Kind { IS_NUMBER, IS_TEXT };

struct Item {
    enum Kind kind;
    union {
        int number;
        char text[8];
    } u;
};

void show(const struct Item *it) {
    if (it->kind == IS_NUMBER) {
        printf("number %d\n", it->u.number);
    } else {
        printf("text %s\n", it->u.text);
    }
}

int main(void) {
    struct Item a = {IS_NUMBER, {.number = 99}};
    struct Item b = {IS_TEXT, {.text = "hello"}};
    show(&a);
    show(&b);
    return 0;
}
```

```text
number 99
text hello
```
