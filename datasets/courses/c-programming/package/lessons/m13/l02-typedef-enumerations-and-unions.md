## Learning objectives

By the end of this lesson you will be able to:

- create readable type names with `typedef`,
- define and use enumerations,
- explain how a union shares memory between members,
- combine an enumeration and a union into a tagged union.

## typedef

`typedef` gives an existing type a new name. It removes the repeated `struct` keyword and makes intent clearer.

```c
#include <stdio.h>

typedef struct {
    double x;
    double y;
} Point;

double squared_distance(Point a, Point b) {
    double dx = a.x - b.x;
    double dy = a.y - b.y;
    return dx * dx + dy * dy;
}

int main(void) {
    Point p = {0.0, 0.0};
    Point q = {3.0, 4.0};
    printf("Squared distance: %.1f\n", squared_distance(p, q));
    return 0;
}
```

```text
Squared distance: 25.0
```

## Enumerations

An `enum` defines a set of named integer constants. The first is 0 unless you say otherwise.

```c
#include <stdio.h>

enum Status { PENDING, ACTIVE, CLOSED };

const char *status_name(enum Status s) {
    switch (s) {
    case PENDING:
        return "pending";
    case ACTIVE:
        return "active";
    case CLOSED:
        return "closed";
    }
    return "unknown";
}

int main(void) {
    enum Status s = ACTIVE;
    printf("Status: %s (value %d)\n", status_name(s), (int)s);
    return 0;
}
```

```text
Status: active (value 1)
```

Use an enumeration instead of "magic numbers" such as `2`: `CLOSED` explains itself and the compiler can warn when a `switch` forgets a case.

## Unions

A **union** stores its members in the **same** memory, so it holds one of them at a time. Its size is that of its largest member.

```c
#include <stdio.h>

union Number {
    int whole;
    double decimal;
};

int main(void) {
    union Number n;

    n.whole = 42;
    printf("whole: %d\n", n.whole);

    n.decimal = 2.5;               // overwrites the same memory
    printf("decimal: %.1f\n", n.decimal);

    printf("size: %zu\n", sizeof(union Number));
    return 0;
}
```

```text
whole: 42
decimal: 2.5
size: 8
```

The size is 8 on typical systems because `double` is the largest member. After the second assignment `n.whole` no longer holds 42; reading a member other than the one last written is unreliable, so a union needs a way to remember which member is valid.

## A tagged union

Pair a union with an enumeration called a **tag**:

```c
#include <stdio.h>

enum Kind { KIND_INT, KIND_DOUBLE };

struct Value {
    enum Kind kind;
    union {
        int whole;
        double decimal;
    } data;
};

void print_value(const struct Value *v) {
    if (v->kind == KIND_INT) {
        printf("int %d\n", v->data.whole);
    } else {
        printf("double %.2f\n", v->data.decimal);
    }
}

int main(void) {
    struct Value a = {KIND_INT, {.whole = 7}};
    struct Value b = {KIND_DOUBLE, {.decimal = 3.14159}};
    print_value(&a);
    print_value(&b);
    return 0;
}
```

```text
int 7
double 3.14
```

This is the standard way to store "one of several kinds of value", for example in an interpreter or a message format.

## Common mistakes

- **Reading a union member other than the one last written** without a tag to tell which is valid.
- **Assuming enum values are always consecutive or that an `enum` variable only holds listed values.** C does not stop you assigning other integers.
- **Forgetting `typedef` makes a name, not a new type**; it creates no new storage.
- **Duplicate enumerator names**, which clash in the same scope.

## Key points

- `typedef` names a type; `enum` names a set of integer constants.
- A union overlays its members in one block of memory.
- Use a tag with a union so you always know which member is valid.
