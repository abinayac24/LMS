## Learning objectives

By the end of this lesson you will be able to:

- declare variables and give them values,
- choose the right primitive type for a value,
- use `String`, constants and `var`,
- convert between types safely.

## What is a variable?

A variable is a named place in memory that holds a value. In Java you must say what **type** of value it holds.

```java
int age = 20;
double price = 19.99;
boolean active = true;
char grade = 'A';
String name = "Ana";
System.out.println(name + " is " + age + " years old.");
```

Output:

```text
Ana is 20 years old.
```

The pattern is `type name = value;`. You can also declare first and assign later: `int count; count = 5;`. Using a variable before it has a value is a compile error.

## The eight primitive types

| Type | Size | Holds | Example |
|------|------|-------|---------|
| `byte` | 8 bits | whole numbers -128 to 127 | `byte b = 100;` |
| `short` | 16 bits | whole numbers -32,768 to 32,767 | `short s = 1000;` |
| `int` | 32 bits | whole numbers about -2.1 billion to 2.1 billion | `int n = 42;` |
| `long` | 64 bits | very large whole numbers | `long big = 3_000_000_000L;` |
| `float` | 32 bits | decimal numbers (about 7 digits) | `float f = 1.5f;` |
| `double` | 64 bits | decimal numbers (about 15 digits) | `double d = 3.14;` |
| `char` | 16 bits | one character | `char c = 'J';` |
| `boolean` | | `true` or `false` | `boolean ok = true;` |

Use `int` for ordinary whole numbers and `double` for ordinary decimals. A `long` literal ends with `L`, a `float` literal with `f`. Underscores in numbers (`3_000_000_000L`) are allowed to make them readable.

## Strings

`String` is not a primitive but a class you use all the time. Text goes in double quotes, a single `char` in single quotes. Joining strings with `+` is called concatenation.

```java
String first = "Java";
String second = "Basics";
String title = first + " " + second;
System.out.println(title);
System.out.println(title.length());
```

Output:

```text
Java Basics
11
```

## Naming rules and style

- Names may contain letters, digits, `_` and `$`, and cannot start with a digit.
- Names are case sensitive: `count` and `Count` are different.
- Reserved words such as `class`, `int` and `if` cannot be used.
- Style: variables and methods use `camelCase` (`totalPrice`), classes use `PascalCase` (`StudentRecord`), constants use `UPPER_SNAKE_CASE`.

## Constants and `var`

```java
final double TAX_RATE = 0.18;     // cannot be changed after assignment
var message = "Hello";            // the compiler infers String
var count = 10;                   // inferred as int
```

`var` only works for local variables that are given a value on the same line. The variable still has one fixed type.

## Converting between types

Java converts automatically when no information can be lost (a *widening* conversion). Going the other way needs an explicit **cast**.

```java
int whole = 7;
double wide = whole;          // widening: 7.0
double pi = 9.7;
int narrow = (int) pi;        // narrowing: decimals are cut off, not rounded
System.out.println(wide);
System.out.println(narrow);
```

Output:

```text
7.0
9
```

## Integer division and overflow

Dividing two `int` values gives an `int`: the remainder is discarded. And an `int` that goes past its maximum wraps around.

```java
System.out.println(7 / 2);
System.out.println(7 / 2.0);
System.out.println(7 % 2);
int max = Integer.MAX_VALUE;
System.out.println(max + 1);
```

Output:

```text
3
3.5
1
-2147483648
```

Use `long` when a number may exceed about 2.1 billion.

## Characters are numbers too

```java
char letter = 'A';
System.out.println(letter + 1);
System.out.println((char) (letter + 1));
```

Output:

```text
66
B
```

`'A'` is stored as the number 65, so `letter + 1` is the `int` 66. The cast `(char)` turns it back into a character.

## Key points

- Declare variables as `type name = value;` and pick `int`, `double`, `boolean`, `char` or `String` for most work.
- `final` makes a constant; `var` lets the compiler infer a local type.
- Casting to a smaller type truncates; integer division drops the remainder; `int` overflow wraps around.
