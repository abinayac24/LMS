## Learning objectives

By the end of this lesson you will be able to:

- define a `struct` and create variables of that type,
- access members with `.` and `->`,
- build arrays of structures and nested structures,
- pass structures to functions efficiently.

## Grouping related data

An array holds many values of **one** type. A **structure** groups values of **different** types that describe one thing, such as a student.

![A struct Student made of three members stored one after another](../../files/img/struct-layout.png)

```c
#include <stdio.h>

struct Student {
    char name[20];
    int roll;
    double gpa;
};

int main(void) {
    struct Student s = {"Asha", 12, 8.7};

    printf("%s (roll %d) has GPA %.1f\n", s.name, s.roll, s.gpa);

    s.gpa = 9.1;
    printf("Updated GPA: %.1f\n", s.gpa);
    return 0;
}
```

```text
Asha (roll 12) has GPA 8.7
Updated GPA: 9.1
```

`struct Student` is a new type. Members are reached with the **dot operator**. Because `name` is an array, assign to it with `snprintf` or `strcpy` after checking the length, not with `=`.

## Designated initialisers

C99 lets you name the members, which is clearer and safe if the order changes. Members you leave out are zero.

```c
struct Student t = {.roll = 7, .name = "Ravi"};
```

## Pointers to structures: the arrow operator

With a pointer, use `->`. `p->roll` means `(*p).roll`.

```c
#include <stdio.h>

struct Student {
    char name[20];
    int roll;
    double gpa;
};

void add_bonus(struct Student *s, double bonus) {
    s->gpa += bonus;
}

void print_student(const struct Student *s) {
    printf("%-6s roll %2d GPA %.1f\n", s->name, s->roll, s->gpa);
}

int main(void) {
    struct Student s = {"Meera", 3, 7.5};
    add_bonus(&s, 0.4);
    print_student(&s);
    return 0;
}
```

```text
Meera  roll  3 GPA 7.9
```

Passing a structure **by value** copies every member. For anything larger than a few bytes pass a pointer, and use `const` when the function only reads.

## Arrays of structures

```c
#include <stdio.h>

struct Student {
    char name[20];
    int roll;
    double gpa;
};

int main(void) {
    struct Student class_list[] = {
        {"Asha", 1, 8.7},
        {"Ravi", 2, 7.2},
        {"Meera", 3, 9.1}
    };
    size_t n = sizeof class_list / sizeof class_list[0];
    double best = 0.0;
    size_t best_index = 0;

    for (size_t i = 0; i < n; i++) {
        if (class_list[i].gpa > best) {
            best = class_list[i].gpa;
            best_index = i;
        }
    }
    printf("Top student: %s (%.1f)\n", class_list[best_index].name, best);
    return 0;
}
```

```text
Top student: Meera (9.1)
```

## Nested structures

```c
struct Date {
    int day, month, year;
};

struct Enrolment {
    struct Student student;
    struct Date joined;
};
```

Access with chained dots: `e.joined.year`.

## Size and padding

The compiler may insert unused **padding bytes** between members so that each is properly aligned for the processor. Therefore `sizeof(struct Student)` can be larger than the sum of its members' sizes. Never assume a size or a layout: use `sizeof`, and never write a structure to a file or send it over a network as raw bytes unless you control both ends.

## Common mistakes

- **Forgetting the `struct` keyword** in the declaration `Student s;` (it works only after a `typedef`, next lesson).
- **Comparing structures with `==`.** It is not allowed; compare members.
- **Assigning a string to a `char` array member with `=`.**
- **Using `.` on a pointer or `->` on a value.**
- **Forgetting the semicolon** after the closing brace of the definition.

## Key points

- A structure groups different types under one name; use `.` on a value and `->` on a pointer.
- Pass large structures by pointer, with `const` if they are read-only.
- Padding means `sizeof` may exceed the sum of the members.
