## Learning objectives

By the end of this lesson you will be able to:

- make decisions with `if`, `else if` and `else`,
- choose between many values with `switch`,
- write short conditions with the ternary operator,
- compare strings correctly.

## `if`, `else if` and `else`

```java
int marks = 82;
if (marks >= 90) {
    System.out.println("Grade: A");
} else if (marks >= 80) {
    System.out.println("Grade: B");
} else if (marks >= 70) {
    System.out.println("Grade: C");
} else {
    System.out.println("Grade: D");
}
```

Output:

```text
Grade: B
```

Java checks the conditions from the top and runs the **first** block whose condition is true; the rest are skipped. The condition must be a `boolean`. Always use braces `{ }`, even for one statement, because forgetting them is a classic source of bugs.

## Combining conditions

```java
int age = 20;
boolean hasId = true;
if (age >= 18 && hasId) {
    System.out.println("Entry allowed");
} else {
    System.out.println("Entry denied");
}
```

Output: `Entry allowed`

## Nested decisions

```java
int number = -4;
if (number != 0) {
    if (number > 0) {
        System.out.println("positive");
    } else {
        System.out.println("negative");
    }
} else {
    System.out.println("zero");
}
```

Output: `negative`

## `switch`

Use `switch` when one value is compared with many constants.

```java
int day = 3;
switch (day) {
    case 1:
        System.out.println("Monday");
        break;
    case 2:
        System.out.println("Tuesday");
        break;
    case 3:
        System.out.println("Wednesday");
        break;
    default:
        System.out.println("Another day");
}
```

Output: `Wednesday`

Without `break` execution *falls through* into the next case. The modern **arrow form** (Java 14 and later) has no fall-through and can return a value:

```java
String day = "SAT";
String type = switch (day) {
    case "SAT", "SUN" -> "Weekend";
    default -> "Weekday";
};
System.out.println(type);
```

Output: `Weekend`

## The ternary operator

`condition ? valueIfTrue : valueIfFalse` is a compact `if`/`else` that produces a value.

```java
int n = 7;
String parity = (n % 2 == 0) ? "even" : "odd";
System.out.println(n + " is " + parity);
```

Output: `7 is odd`

Use it for simple choices only; use `if` when the logic needs more than one line.

## Comparing strings

Never use `==` to compare the *contents* of strings. It checks whether two variables refer to the same object. Use `equals`:

```java
String answer = "Yes";
System.out.println(answer.equals("Yes"));
System.out.println(answer.equals("yes"));
System.out.println(answer.equalsIgnoreCase("yes"));
```

Output:

```text
true
false
true
```

## Key points

- The first true branch of an `if`/`else if` chain runs; always use braces.
- `switch` with arrows is the safest form; classic `switch` needs `break`.
- Compare strings with `equals`, not `==`.
