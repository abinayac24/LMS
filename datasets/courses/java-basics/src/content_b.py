"""Java Basics, modules 4 to 6 (operators, conditionals, loops)."""

from content_a import L

M4_L1 = r'''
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
'''

M4_EX = r'''
## Exercises

### Exercise 1: evaluate by hand
Work out the value of each expression, then check by running it:
a. `8 + 2 * 3 - 4 / 2`
b. `(8 + 2) * (3 - 4) / 2`
c. `17 % 5 + 17 / 5`

### Exercise 2: average of three
Given `int a = 4, b = 7, c = 10;` print their average as a decimal number.

### Exercise 3: seconds to hours, minutes, seconds
Convert `3725` seconds into hours, minutes and seconds using `/` and `%`. Print `1h 2m 5s`.

### Exercise 4: temperature
Convert 100 degrees Celsius to Fahrenheit with `c * 9 / 5.0 + 32`.

### Exercise 5: even or odd
For `int n = 14;` print whether `n` is even using the `%` operator and a boolean expression.

## Worked solutions

**Exercise 1.** a = `8 + 6 - 2 = 12`. b = `10 * -1 / 2 = -10 / 2 = -5`. c = `2 + 3 = 5`.

**Exercise 2.**

```java
public class Average {
    public static void main(String[] args) {
        int a = 4, b = 7, c = 10;
        System.out.println((a + b + c) / 3.0);
    }
}
```

Output: `7.0`

**Exercise 3.**

```java
public class Clock {
    public static void main(String[] args) {
        int total = 3725;
        int hours = total / 3600;
        int minutes = (total % 3600) / 60;
        int seconds = total % 60;
        System.out.println(hours + "h " + minutes + "m " + seconds + "s");
    }
}
```

Output: `1h 2m 5s`

**Exercise 4.**

```java
public class Fahrenheit {
    public static void main(String[] args) {
        int c = 100;
        System.out.println(c * 9 / 5.0 + 32);
    }
}
```

Output: `212.0`

**Exercise 5.**

```java
public class Parity {
    public static void main(String[] args) {
        int n = 14;
        boolean even = n % 2 == 0;
        System.out.println("n is even: " + even);
    }
}
```

Output: `n is even: true`
'''

M4_QZ = r'''
## Knowledge check

1. What is the value of `9 / 2`?
2. What is the value of `9 % 2`?
3. After `int x = 4; int y = x++;`, what are `x` and `y`?
4. What does `5 > 3 && 2 > 4` evaluate to?
5. What is printed by `System.out.println("n=" + 1 + 2);`?
6. Why is `d != 0 && 10 / d > 1` safe when `d` is 0?
7. What does `x *= 3` mean?
8. Which operator checks equality: `=` or `==`?

## Answer key

1. `4`
2. `1`
3. `x` is 5 and `y` is 4.
4. `false`
5. `n=12`
6. `&&` short-circuits: when `d != 0` is false the right side is never evaluated.
7. `x = x * 3`.
8. `==` (a single `=` assigns).
'''

M5_L1 = r'''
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
'''

M5_EX = r'''
## Exercises

### Exercise 1: leap year
A year is a leap year if it is divisible by 4, except years divisible by 100 that are not divisible by 400. Print whether 2024, 1900 and 2000 are leap years.

### Exercise 2: largest of three
Given `int a = 12, b = 45, c = 30;` print the largest using `if` statements.

### Exercise 3: discount
A shop gives 10 percent off orders of 1000 or more and 5 percent off orders of 500 or more. Compute and print the payable amount for an order of 1200, then change the order to 600 and run it again. Use whole-number percentages.

### Exercise 4: month name
Use an arrow `switch` to print the number of days (assume a non-leap year) for a month number `m`. Try 2, 4 and 12.

### Exercise 5: triangle type
Given three sides `5, 5, 8`, print `equilateral`, `isosceles` or `scalene`.

## Worked solutions

**Exercise 1.**

```java
public class Leap {
    static boolean isLeap(int y) {
        return (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;
    }

    public static void main(String[] args) {
        System.out.println(2024 + " " + isLeap(2024));
        System.out.println(1900 + " " + isLeap(1900));
        System.out.println(2000 + " " + isLeap(2000));
    }
}
```

Output:

```text
2024 true
1900 false
2000 true
```

(The helper `isLeap` is a method; methods are covered in module 8.)

**Exercise 2.**

```java
public class Largest {
    public static void main(String[] args) {
        int a = 12, b = 45, c = 30;
        int largest = a;
        if (b > largest) {
            largest = b;
        }
        if (c > largest) {
            largest = c;
        }
        System.out.println("Largest: " + largest);
    }
}
```

Output: `Largest: 45`

**Exercise 3.**

```java
public class Discount {
    public static void main(String[] args) {
        int order = 1200;            // change to 600 and run again
        int percent = 0;
        if (order >= 1000) {
            percent = 10;
        } else if (order >= 500) {
            percent = 5;
        }
        System.out.println(order + " -> " + (order - order * percent / 100));
    }
}
```

Output: `1200 -> 1080`. With `order = 600` the output is `600 -> 570`.

**Exercise 4.**

```java
public class Days {
    public static void main(String[] args) {
        int m = 4;                   // try 2 and 12 as well
        int days = switch (m) {
            case 2 -> 28;
            case 4, 6, 9, 11 -> 30;
            default -> 31;
        };
        System.out.println("Month " + m + ": " + days);
    }
}
```

Output: `Month 4: 30`. With `m = 2` it prints `Month 2: 28`, and with `m = 12` it prints `Month 12: 31`.

**Exercise 5.**

```java
public class Triangle {
    public static void main(String[] args) {
        int a = 5, b = 5, c = 8;
        if (a == b && b == c) {
            System.out.println("equilateral");
        } else if (a == b || b == c || a == c) {
            System.out.println("isosceles");
        } else {
            System.out.println("scalene");
        }
    }
}
```

Output: `isosceles`
'''

M5_QZ = r'''
## Knowledge check

1. What must the condition inside `if (...)` be?
2. If `marks` is 95, which branch of an `if (marks >= 90) ... else if (marks >= 80)` chain runs?
3. What happens in a classic `switch` if you forget `break`?
4. What does `int r = (5 > 3) ? 10 : 20;` assign to `r`?
5. Which method should you use to compare the contents of two strings?
6. Why use braces even for a one-line `if`?
7. In the arrow form `case "SAT", "SUN" -> ...`, what does the comma mean?

## Answer key

1. A `boolean` expression.
2. Only the first one (`marks >= 90`); the others are skipped.
3. Execution falls through into the next case.
4. `10`.
5. `equals` (or `equalsIgnoreCase`).
6. Without braces only the next statement belongs to the `if`, so adding a second line later silently changes the logic.
7. It lists several values that share the same result.
'''

M6_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- repeat work with `while`, `do-while` and `for` loops,
- control loops with `break` and `continue`,
- build nested loops and classic loop patterns.

## The `while` loop

A `while` loop repeats as long as its condition is true. The condition is checked *before* each pass.

```java
int count = 1;
while (count <= 3) {
    System.out.println("Round " + count);
    count++;
}
```

Output:

```text
Round 1
Round 2
Round 3
```

If nothing in the loop ever makes the condition false, the loop never ends (an *infinite loop*). Always make sure the loop variable changes.

## The `do-while` loop

A `do-while` loop checks its condition *after* the body, so the body always runs at least once.

```java
int n = 10;
do {
    System.out.println("n is " + n);
    n++;
} while (n < 5);
```

Output: `n is 10`

## The `for` loop

A `for` loop puts the start, the condition and the step on one line. It is the usual choice when you know how many times to repeat.

```java
for (int i = 1; i <= 5; i++) {
    System.out.println(i * i);
}
```

Output:

```text
1
4
9
16
25
```

A running total:

```java
int sum = 0;
for (int i = 1; i <= 5; i++) {
    sum += i;
}
System.out.println("Sum = " + sum);
```

Output: `Sum = 15`

## `break` and `continue`

`break` leaves the loop immediately. `continue` skips the rest of the current pass and moves to the next.

```java
for (int i = 1; i <= 10; i++) {
    if (i % 2 == 0) {
        continue;       // skip even numbers
    }
    if (i > 7) {
        break;          // stop after 7
    }
    System.out.println(i);
}
```

Output:

```text
1
3
5
7
```

## Nested loops

A loop inside a loop runs the inner loop completely for every pass of the outer one.

```java
for (int row = 1; row <= 3; row++) {
    for (int col = 1; col <= row; col++) {
        System.out.print("*");
    }
    System.out.println();
}
```

Output:

```text
*
**
***
```

## A worked pattern: factorial

```java
int number = 5;
long factorial = 1;
for (int i = 2; i <= number; i++) {
    factorial *= i;
}
System.out.println(number + "! = " + factorial);
```

Output: `5! = 120`

## Key points

- Use `for` when the count is known, `while` when it depends on a condition, `do-while` when the body must run at least once.
- `break` exits a loop; `continue` skips to the next pass.
- Make sure every loop has a way to end.
'''

M6_EX = r'''
## Exercises

### Exercise 1: sum of even numbers
Print the sum of the even numbers from 1 to 10.

### Exercise 2: multiplication table
Print the table of 7 from `7 x 1 = 7` to `7 x 5 = 35`.

### Exercise 3: digits
For `int n = 1234;` use a `while` loop with `% 10` and `/ 10` to print the sum of the digits.

### Exercise 4: reverse a number
Reverse `1234` into `4321` with a loop.

### Exercise 5: right triangle of numbers
Print this pattern with nested loops:

```text
1
12
123
1234
```

## Worked solutions

**Exercise 1.**

```java
public class EvenSum {
    public static void main(String[] args) {
        int sum = 0;
        for (int i = 2; i <= 10; i += 2) {
            sum += i;
        }
        System.out.println(sum);
    }
}
```

Output: `30`

**Exercise 2.**

```java
public class Table {
    public static void main(String[] args) {
        for (int i = 1; i <= 5; i++) {
            System.out.println("7 x " + i + " = " + 7 * i);
        }
    }
}
```

Output:

```text
7 x 1 = 7
7 x 2 = 14
7 x 3 = 21
7 x 4 = 28
7 x 5 = 35
```

**Exercise 3.**

```java
public class DigitSum {
    public static void main(String[] args) {
        int n = 1234;
        int sum = 0;
        while (n > 0) {
            sum += n % 10;
            n /= 10;
        }
        System.out.println(sum);
    }
}
```

Output: `10`

**Exercise 4.**

```java
public class Reverse {
    public static void main(String[] args) {
        int n = 1234;
        int reversed = 0;
        while (n > 0) {
            reversed = reversed * 10 + n % 10;
            n /= 10;
        }
        System.out.println(reversed);
    }
}
```

Output: `4321`

**Exercise 5.**

```java
public class NumberTriangle {
    public static void main(String[] args) {
        for (int row = 1; row <= 4; row++) {
            for (int col = 1; col <= row; col++) {
                System.out.print(col);
            }
            System.out.println();
        }
    }
}
```
'''

M6_QZ = r'''
## Knowledge check

1. Which loop always runs its body at least once?
2. How many times does `for (int i = 0; i < 5; i++)` repeat?
3. What does `continue` do?
4. What does `break` do?
5. What is wrong with `while (true) { }` with no `break`?
6. After `for (int i = 1; i <= 3; i++) { }` has finished, what would `i` be if it were still visible?
7. How many `*` characters does a nested loop print if the outer loop runs 3 times and the inner loop 4 times?

## Answer key

1. `do-while`.
2. 5 times (i = 0, 1, 2, 3, 4).
3. It skips the rest of the current pass and starts the next one.
4. It ends the loop immediately.
5. It is an infinite loop: nothing ever stops it.
6. `4` (the loop ends when the condition `i <= 3` becomes false). The variable `i` is only visible inside the loop, so you cannot actually read it afterwards.
7. 12 (3 x 4).
'''

MODULES = [
    {
        "n": 4,
        "title": "Operators and expressions",
        "description": "Arithmetic, assignment, comparison and logical operators, operator precedence and the Math class.",
        "learn": [L("Operators, precedence and the Math class", 35, M4_L1)],
        "practice": L("Hands-on exercises: operators", 25, M4_EX),
        "check": L("Knowledge check: operators and expressions", 10, M4_QZ),
    },
    {
        "n": 5,
        "title": "Conditional statements",
        "description": "Make decisions with if, else if, else, switch and the ternary operator, and compare strings correctly.",
        "learn": [L("Decisions with if, switch and the ternary operator", 35, M5_L1)],
        "practice": L("Hands-on exercises: conditions", 30, M5_EX),
        "check": L("Knowledge check: conditional statements", 10, M5_QZ),
    },
    {
        "n": 6,
        "title": "Loops",
        "description": "Repeat work with while, do-while and for loops, control them with break and continue and build nested loop patterns.",
        "learn": [L("while, do-while and for loops", 35, M6_L1)],
        "practice": L("Hands-on exercises: loops", 30, M6_EX),
        "check": L("Knowledge check: loops", 10, M6_QZ),
    },
]
