## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, assignment, comparison and logical operators,
- predict the result of an expression using operator precedence,
- use the `Math` class for common calculations.

## Arithmetic operators

```java
int a = 10;
int b = 3;
System.out.println(a + b);
System.out.println(a - b);
System.out.println(a * b);
System.out.println(a / b);
System.out.println(a % b);
System.out.println(a / (double) b);
```

Output:

```text
13
7
30
3
1
3.3333333333333335
```

`/` between two `int` values is integer division and `%` gives the remainder. Casting one operand to `double` gives a decimal result.

## Assignment and compound assignment

| Operator | Same as |
|----------|---------|
| `x += 5` | `x = x + 5` |
| `x -= 5` | `x = x - 5` |
| `x *= 2` | `x = x * 2` |
| `x /= 2` | `x = x / 2` |
| `x %= 3` | `x = x % 3` |

## Increment and decrement

`++` adds 1 and `--` subtracts 1. Written *after* the variable (postfix) the old value is used first; written *before* (prefix) the new value is used.

```java
int x = 5;
int y = x++;      // y gets 5, then x becomes 6
int z = ++x;      // x becomes 7, then z gets 7
System.out.println(x + " " + y + " " + z);
```

Output:

```text
7 5 7
```

Using `++` on its own line (`count++;`) is the most readable form. Avoid mixing it into larger expressions.

## Comparison operators

They produce a `boolean`: `==` (equal), `!=` (not equal), `<`, `>`, `<=`, `>=`.

```java
int age = 25;
System.out.println(age >= 18);
System.out.println(age == 30);
```

Output:

```text
true
false
```

A very common mistake is writing `=` (assignment) where `==` (comparison) is meant. Also never compare `String` contents with `==`; use `.equals(...)`, covered in a later module.

## Logical operators

| Operator | Meaning | `true && false` style example |
|----------|---------|-------------------------------|
| `&&` | AND: both must be true | `true && false` is `false` |
| `\|\|` | OR: at least one true | `true \|\| false` is `true` |
| `!` | NOT: flips the value | `!true` is `false` |

```java
boolean adult = true;
boolean student = false;
System.out.println(adult && student);
System.out.println(adult || student);
System.out.println(!adult);
```

Output:

```text
false
true
false
```

`&&` and `||` use **short-circuit** evaluation: the right side is only evaluated when needed. This protects you from errors:

```java
int d = 0;
boolean safe = d != 0 && 10 / d > 1;   // 10 / d is never evaluated
System.out.println(safe);
```

Output: `false` (no division by zero happens).

## Precedence: which part is evaluated first?

From highest to lowest (simplified): parentheses, `++ -- !`, `* / %`, `+ -`, comparisons, `&&`, `||`, assignment. When in doubt, add parentheses.

```java
System.out.println(2 + 3 * 4);
System.out.println((2 + 3) * 4);
System.out.println(10 - 2 - 3);
System.out.println(1 + 2 + "x");
System.out.println("x" + 1 + 2);
```

Output:

```text
14
20
5
3x
x12
```

The last two show that `+` works left to right: `1 + 2` is added first and then joined to `"x"`, whereas `"x" + 1` already makes a string.

## The `Math` class

```java
System.out.println(Math.pow(2, 10));
System.out.println(Math.sqrt(16));
System.out.println(Math.abs(-7));
System.out.println(Math.max(3, 9));
System.out.println(Math.min(3, 9));
System.out.println(Math.round(2.5));
```

Output:

```text
1024.0
4.0
7
9
3
3
```

`Math.pow` and `Math.sqrt` always return a `double`.

## Key points

- `/` on integers drops the remainder; `%` gives the remainder.
- `x++` uses the old value, `++x` the new one.
- `&&` and `||` short-circuit; use parentheses to make precedence obvious.
