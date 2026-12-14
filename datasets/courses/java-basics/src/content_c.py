"""Java Basics, modules 7 to 9 (arrays and strings, methods, classes and objects)."""

from content_a import L

M7_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- create and use one-dimensional and two-dimensional arrays,
- loop over arrays and use the `Arrays` helper class,
- avoid index errors.

## What is an array?

An array holds a fixed number of values of the same type, stored one after another. Each value has an **index** starting at **0**.

```java
import java.util.Arrays;

public class ArrayDemo {
    public static void main(String[] args) {
        int[] scores = {70, 85, 90};
        System.out.println(scores.length);
        System.out.println(scores[1]);
        scores[1] = 88;
        System.out.println(Arrays.toString(scores));
    }
}
```

Output:

```text
3
85
[70, 88, 90]
```

`scores.length` is the number of elements (no parentheses). The valid indexes of an array of length 3 are 0, 1 and 2. Using any other index throws an `ArrayIndexOutOfBoundsException`.

## Creating arrays

```java
int[] a = new int[3];           // three ints, all 0
String[] names = new String[2]; // two Strings, both null
double[] prices = {9.5, 12.0};
System.out.println(Arrays.toString(a));
System.out.println(Arrays.toString(names));
```

Output:

```text
[0, 0, 0]
[null, null]
```

New arrays are filled with default values: `0` for numbers, `false` for `boolean`, `null` for objects. The size of an array cannot change after it is created. (Collections, covered in module 14, can grow.)

## Looping over an array

```java
int[] scores = {70, 88, 90};
int sum = 0;
for (int i = 0; i < scores.length; i++) {
    sum += scores[i];
}
System.out.println("Sum = " + sum);

for (int s : scores) {          // enhanced for: read every element
    System.out.println(s);
}
```

Output:

```text
Sum = 248
70
88
90
```

Use the enhanced `for` when you only need to read the values. Use the indexed `for` when you need the position or want to change elements.

## Useful `Arrays` methods

```java
int[] data = {5, 2, 9, 1};
Arrays.sort(data);
System.out.println(Arrays.toString(data));
System.out.println(Arrays.binarySearch(data, 5));
int[] copy = Arrays.copyOf(data, 6);
System.out.println(Arrays.toString(copy));
```

Output:

```text
[1, 2, 5, 9]
2
[1, 2, 5, 9, 0, 0]
```

`binarySearch` only works on a sorted array and returns the index of the value.

## Two-dimensional arrays

An array of arrays models a table.

```java
int[][] grid = {
    {1, 2, 3},
    {4, 5, 6}
};
System.out.println(grid[1][2]);
for (int[] row : grid) {
    System.out.println(Arrays.toString(row));
}
```

Output:

```text
6
[1, 2, 3]
[4, 5, 6]
```

`grid[1][2]` means row 1, column 2 (counting from 0).

## Key points

- Indexes start at 0; the last index is `length - 1`.
- Array size is fixed; new arrays hold default values.
- `Arrays.toString` and `Arrays.sort` save a lot of work.
'''

M7_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- use the most common `String` methods,
- explain why strings are immutable,
- build strings efficiently with `StringBuilder`.

## Strings are objects

A `String` is a sequence of characters. Unlike arrays, strings come with many ready-made methods.

```java
String text = "Java Basics";
System.out.println(text.length());
System.out.println(text.charAt(0));
System.out.println(text.substring(0, 4));
System.out.println(text.substring(5));
System.out.println(text.indexOf("Basics"));
System.out.println(text.toUpperCase());
System.out.println(text.replace("a", "A"));
System.out.println(text.contains("Java"));
```

Output:

```text
11
J
Java
Basics
5
JAVA BASICS
JAvA BAsics
true
```

`substring(start, end)` includes `start` and excludes `end`. `indexOf` returns `-1` when nothing is found.

## Immutability

Strings **never change**. Methods such as `toUpperCase` or `replace` return a *new* string and leave the original untouched.

```java
String s = "hello";
s.toUpperCase();                 // result thrown away
System.out.println(s);
s = s.toUpperCase();             // keep the result
System.out.println(s);
```

Output:

```text
hello
HELLO
```

## Cleaning, splitting and joining

```java
String raw = "  red,green,blue  ";
String[] parts = raw.trim().split(",");
System.out.println(parts.length);
System.out.println(parts[1]);
System.out.println(String.join("-", parts));
```

Output:

```text
3
green
red-green-blue
```

## Comparing strings

```java
System.out.println("apple".equals("apple"));
System.out.println("apple".compareTo("banana"));
System.out.println("Apple".equalsIgnoreCase("apple"));
```

Output:

```text
true
-1
true
```

`compareTo` returns a negative number when the first string comes earlier in alphabetical order, `0` when equal, and a positive number when later.

## Numbers and strings

```java
int n = Integer.parseInt("42");
String back = String.valueOf(n + 1);
System.out.println(n + 1);
System.out.println(back + "!");
```

Output:

```text
43
43!
```

`Integer.parseInt` throws a `NumberFormatException` if the text is not a valid number. You will handle that in the exceptions module.

## `StringBuilder`

Joining strings in a loop with `+` creates many temporary objects. `StringBuilder` is a *mutable* sequence made for that job.

```java
StringBuilder sb = new StringBuilder();
for (int i = 1; i <= 3; i++) {
    sb.append(i).append(' ');
}
sb.append("go");
System.out.println(sb);
System.out.println(sb.reverse());
```

Output:

```text
1 2 3 go
og 3 2 1
```

## Key points

- String methods return new strings; the original never changes.
- Use `equals` to compare text and `substring(start, end)` to cut it.
- Use `StringBuilder` when building a string in a loop.
'''

M7_EX = r'''
## Exercises

### Exercise 1: largest element
Find the largest value in `{4, 9, 2, 7}` with a loop.

### Exercise 2: reverse an array
Reverse `{1, 2, 3, 4}` in place and print it with `Arrays.toString`.

### Exercise 3: count vowels
Count the vowels in the string `"education"`.

### Exercise 4: palindrome
Check whether `"level"` reads the same forwards and backwards.

### Exercise 5: matrix sum
Add up all the numbers in `{{1, 2}, {3, 4}}`.

## Worked solutions

**Exercise 1.**

```java
public class MaxValue {
    public static void main(String[] args) {
        int[] data = {4, 9, 2, 7};
        int max = data[0];
        for (int value : data) {
            if (value > max) {
                max = value;
            }
        }
        System.out.println("Max = " + max);
    }
}
```

Output: `Max = 9`

**Exercise 2.**

```java
import java.util.Arrays;

public class ReverseArray {
    public static void main(String[] args) {
        int[] a = {1, 2, 3, 4};
        for (int i = 0; i < a.length / 2; i++) {
            int temp = a[i];
            a[i] = a[a.length - 1 - i];
            a[a.length - 1 - i] = temp;
        }
        System.out.println(Arrays.toString(a));
    }
}
```

Output: `[4, 3, 2, 1]`

**Exercise 3.**

```java
public class Vowels {
    public static void main(String[] args) {
        String word = "education";
        int count = 0;
        for (int i = 0; i < word.length(); i++) {
            char c = word.charAt(i);
            if ("aeiou".indexOf(c) >= 0) {
                count++;
            }
        }
        System.out.println("Vowels: " + count);
    }
}
```

Output: `Vowels: 5`

**Exercise 4.**

```java
public class Palindrome {
    public static void main(String[] args) {
        String word = "level";
        String reversed = new StringBuilder(word).reverse().toString();
        System.out.println(word.equals(reversed));
    }
}
```

Output: `true`

**Exercise 5.**

```java
public class MatrixSum {
    public static void main(String[] args) {
        int[][] m = {{1, 2}, {3, 4}};
        int sum = 0;
        for (int[] row : m) {
            for (int value : row) {
                sum += value;
            }
        }
        System.out.println(sum);
    }
}
```

Output: `10`
'''

M7_QZ = r'''
## Knowledge check

1. What is the index of the first element of an array?
2. What is `args.length` for an array with five elements?
3. What exception occurs when you use an index outside an array?
4. What is the default value of each element in `new int[3]`?
5. Does `text.toUpperCase()` change `text`?
6. What does `"Java".substring(1, 3)` return?
7. What does `indexOf` return when the text is not found?
8. Why use `StringBuilder` in a loop?

## Answer key

1. `0`.
2. `5` (and the last valid index is 4).
3. `ArrayIndexOutOfBoundsException`.
4. `0`.
5. No. Strings are immutable; the method returns a new string.
6. `"av"` (characters at index 1 and 2).
7. `-1`.
8. It changes one object instead of creating many temporary strings.
'''

M8_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- write methods with parameters and return values,
- overload methods and use varargs,
- explain how arguments are passed,
- write a simple recursive method.

## Why methods?

A method is a named block of code that does one job. Methods let you reuse code, give steps a clear name and break a big problem into small ones. So far you have used `main`; now you will write your own. In this module the methods are `static`, which means you call them directly without creating an object.

## Declaring and calling a method

```java
public class Methods {
    static int add(int a, int b) {
        return a + b;
    }

    static void greet(String name) {
        System.out.println("Hello, " + name + "!");
    }

    public static void main(String[] args) {
        int total = add(2, 3);
        System.out.println(total);
        greet("Ana");
    }
}
```

Output:

```text
5
Hello, Ana!
```

A method declaration has a **return type** (`int`, or `void` if it returns nothing), a **name**, a list of **parameters** and a **body**. `return` sends a value back and ends the method. The values you pass when calling are called **arguments**.

## Overloading

Several methods can share a name if their parameter lists differ.

```java
static double area(double radius) {
    return 3.0 * radius * radius;      // rough circle area
}

static double area(double width, double height) {
    return width * height;
}

public static void main(String[] args) {
    System.out.println(area(3, 4));
    System.out.println(area(2));
}
```

Output:

```text
12.0
12.0
```

Java picks the version that matches the arguments.

## Variable arguments

`int... nums` accepts any number of `int` values as an array.

```java
static int sum(int... nums) {
    int total = 0;
    for (int n : nums) {
        total += n;
    }
    return total;
}

public static void main(String[] args) {
    System.out.println(sum());
    System.out.println(sum(1, 2, 3));
}
```

Output:

```text
0
6
```

## Pass by value

Java always passes a **copy of the value**. A method cannot change the caller's primitive variable.

```java
static void change(int x) {
    x = 99;
}

public static void main(String[] args) {
    int n = 5;
    change(n);
    System.out.println(n);
}
```

Output: `5`

For objects and arrays the copy is a copy of the *reference*, so the method can change the contents of the same array or object (but cannot make the caller's variable point elsewhere).

```java
static void fill(int[] data) {
    data[0] = 99;
}

public static void main(String[] args) {
    int[] values = {1, 2, 3};
    fill(values);
    System.out.println(values[0]);
}
```

Output: `99`

## Scope

A variable exists only inside the braces where it is declared. Parameters and variables declared in a method are **local** to it and disappear when the method ends.

## Recursion

A method can call itself. Every recursive method needs a **base case** that stops the recursion.

```java
static long factorial(int n) {
    if (n <= 1) {
        return 1;                       // base case
    }
    return n * factorial(n - 1);       // recursive case
}

static int fib(int n) {
    if (n < 2) {
        return n;
    }
    return fib(n - 1) + fib(n - 2);
}

public static void main(String[] args) {
    System.out.println(factorial(5));
    System.out.println(fib(7));
}
```

Output:

```text
120
13
```

Recursion is elegant but can be slow or overflow the stack for large inputs; a loop is often better for simple counting.

## Key points

- A method has a return type, name, parameters and body; `void` means no value is returned.
- Overloading means the same name with different parameters.
- Java passes copies of values; for objects the copy is of the reference.
- Recursive methods need a base case.
'''

M8_EX = r'''
## Exercises

### Exercise 1: prime numbers
Write `static boolean isPrime(int n)` and test it with 17 and 18.

### Exercise 2: maximum of three
Write `static int max3(int a, int b, int c)`. Test with `(3, 9, 5)`.

### Exercise 3: power
Write `static long power(int base, int exponent)` with a loop (no `Math.pow`). Test with `(2, 5)`.

### Exercise 4: reverse a string
Write `static String reverse(String s)` and test it with `"java"`.

### Exercise 5: countdown
Write a recursive method that prints `3`, `2`, `1`, `Go!`.

## Worked solutions

All solutions are placed in one class `Utils`:

```java
public class Utils {
    static boolean isPrime(int n) {
        if (n < 2) {
            return false;
        }
        for (int i = 2; i * i <= n; i++) {
            if (n % i == 0) {
                return false;
            }
        }
        return true;
    }

    static int max3(int a, int b, int c) {
        return Math.max(a, Math.max(b, c));
    }

    static long power(int base, int exponent) {
        long result = 1;
        for (int i = 0; i < exponent; i++) {
            result *= base;
        }
        return result;
    }

    static String reverse(String s) {
        return new StringBuilder(s).reverse().toString();
    }

    static void countdown(int n) {
        if (n == 0) {
            System.out.println("Go!");
            return;
        }
        System.out.println(n);
        countdown(n - 1);
    }

    public static void main(String[] args) {
        System.out.println(isPrime(17));
        System.out.println(isPrime(18));
        System.out.println(max3(3, 9, 5));
        System.out.println(power(2, 5));
        System.out.println(reverse("java"));
        countdown(3);
    }
}
```

Output:

```text
true
false
9
32
avaj
3
2
1
Go!
```
'''

M8_QZ = r'''
## Knowledge check

1. What does the return type `void` mean?
2. What is the difference between a parameter and an argument?
3. What is method overloading?
4. After `change(n)` where `change` sets its own parameter `x = 99`, what is `n`?
5. What is a base case in recursion?
6. What does `int... nums` allow?
7. Where can a local variable be used?

## Answer key

1. The method does not return a value.
2. A parameter is the variable in the method declaration; an argument is the value passed when calling it.
3. Several methods with the same name but different parameter lists.
4. Unchanged. Java passes a copy of the value.
5. The condition under which the method stops calling itself.
6. Zero or more `int` arguments, received as an array.
7. Only inside the block (braces) where it is declared.
'''

M9_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain what classes and objects are,
- define a class with fields and methods,
- create objects and use references,
- explain `null` and the keyword `this`.

## Classes and objects

A **class** is a blueprint: it describes what data something has (**fields**) and what it can do (**methods**). An **object** is one real thing created from that blueprint. A `Student` class describes students in general; `Ana` and `Ravi` are two separate `Student` objects.

```java
public class Student {
    String name;
    int marks;

    void describe() {
        System.out.println(name + " scored " + marks);
    }
}
```

Fields hold the state of each object. Methods work with that state. This class has no `main`; it is a blueprint only.

## Creating and using objects

```java
public class School {
    public static void main(String[] args) {
        Student first = new Student();
        first.name = "Ana";
        first.marks = 82;

        Student second = new Student();
        second.name = "Ravi";
        second.marks = 75;

        first.describe();
        second.describe();
    }
}
```

Output:

```text
Ana scored 82
Ravi scored 75
```

`new Student()` creates an object. The dot (`first.name`) reaches into that object. Each object has its own copy of the fields, so changing `second` does not affect `first`.

## Objects live on the heap, variables hold references

![The variables on the stack hold references to Person objects on the heap](../../files/img/stack-heap.png)

A variable such as `first` does not contain the object. It holds a **reference** (an address) to an object on the heap. This has an important consequence: copying a variable copies the reference, not the object.

```java
Student a = new Student();
a.name = "Ana";
Student b = a;          // b refers to the SAME object
b.name = "Ravi";
System.out.println(a.name);
```

Output: `Ravi`

Both variables point at one object, so a change through `b` is visible through `a`.

## `null`

A reference that points to nothing holds `null`. Calling a method on `null` throws a `NullPointerException`.

```java
Student nobody = null;
System.out.println(nobody == null);
```

Output: `true`

Fields that are not assigned get default values: `0` for numbers, `false` for `boolean`, `null` for references such as `String`.

## Methods that use the object's data

```java
public class Account {
    double balance;

    void deposit(double amount) {
        balance = balance + amount;
    }

    double getBalance() {
        return balance;
    }
}
```

```java
Account account = new Account();
account.deposit(500);
account.deposit(250);
System.out.println(account.getBalance());
```

Output: `750.0`

## The keyword `this`

Inside a method, `this` means "the object this method was called on". It is needed when a parameter has the same name as a field.

```java
void setMarks(int marks) {
    this.marks = marks;     // the field on the left, the parameter on the right
}
```

## `toString`

Printing an object directly shows something like `Student@1b6d3586`, which is not useful. Define a `toString` method to control the text:

```java
@Override
public String toString() {
    return name + " (" + marks + ")";
}
```

After adding it to `Student`, `System.out.println(first)` prints `Ana (82)`.

## Key points

- A class is a blueprint with fields and methods; an object is an instance made with `new`.
- Variables hold references; copying a variable copies the reference.
- `this` refers to the current object; `null` means "no object".
'''

M9_EX = r'''
## Exercises

### Exercise 1: a Book class
Create a class `Book` with fields `title` (String) and `pages` (int) and a method `describe()` that prints `Java Basics has 300 pages`. Create one object and call the method.

### Exercise 2: a Rectangle
Create a class `Rectangle` with `width` and `height` (both `double`) and a method `area()` that returns the area. Print the area of a 4 by 5 rectangle.

### Exercise 3: a counter
Create a class `Counter` with an `int count` field and methods `increment()` and `getCount()`. Call `increment` three times and print the count.

### Exercise 4: references
What does this code print? Explain.

```java
Rectangle r1 = new Rectangle();
r1.width = 2;
Rectangle r2 = r1;
r2.width = 10;
System.out.println(r1.width);
```

## Worked solutions

**Exercise 1.**

```java
public class Book {
    String title;
    int pages;

    void describe() {
        System.out.println(title + " has " + pages + " pages");
    }

    public static void main(String[] args) {
        Book book = new Book();
        book.title = "Java Basics";
        book.pages = 300;
        book.describe();
    }
}
```

Output: `Java Basics has 300 pages`

**Exercise 2.**

```java
public class Rectangle {
    double width;
    double height;

    double area() {
        return width * height;
    }

    public static void main(String[] args) {
        Rectangle r = new Rectangle();
        r.width = 4;
        r.height = 5;
        System.out.println(r.area());
    }
}
```

Output: `20.0`

**Exercise 3.**

```java
public class Counter {
    int count;

    void increment() {
        count++;
    }

    int getCount() {
        return count;
    }

    public static void main(String[] args) {
        Counter c = new Counter();
        c.increment();
        c.increment();
        c.increment();
        System.out.println(c.getCount());
    }
}
```

Output: `3`

**Exercise 4.** It prints `10.0`. `r2` is a copy of the reference, so both variables point at the same `Rectangle` object. Changing `width` through `r2` changes the one shared object.
'''

M9_QZ = r'''
## Knowledge check

1. What is the difference between a class and an object?
2. Which keyword creates an object?
3. What do two variables hold after `Student b = a;`?
4. What is the default value of an uninitialised `String` field?
5. What exception occurs when you call a method on `null`?
6. What does `this` refer to?
7. Why define a `toString` method?

## Answer key

1. A class is a blueprint; an object is one instance created from it.
2. `new`.
3. Two references to the same object.
4. `null`.
5. `NullPointerException`.
6. The current object, the one the method was called on.
7. To control the text shown when the object is printed or joined to a string.
'''

MODULES = [
    {
        "n": 7,
        "title": "Arrays and strings",
        "description": "Store groups of values in arrays, work with text using String and StringBuilder and use the Arrays helper class.",
        "learn": [L("Arrays and the Arrays class", 35, M7_L1), L("Working with Strings", 35, M7_L2)],
        "practice": L("Hands-on exercises: arrays and strings", 40, M7_EX),
        "check": L("Knowledge check: arrays and strings", 10, M7_QZ),
    },
    {
        "n": 8,
        "title": "Methods",
        "description": "Organise code into reusable methods with parameters and return values, overloading, varargs and recursion.",
        "learn": [L("Writing and calling methods", 40, M8_L1)],
        "practice": L("Hands-on exercises: methods", 35, M8_EX),
        "check": L("Knowledge check: methods", 10, M8_QZ),
    },
    {
        "n": 9,
        "title": "Classes and objects",
        "description": "Model real things with classes, fields and methods, create objects, understand references and null, and use this and toString.",
        "learn": [L("Classes, objects and references", 40, M9_L1)],
        "practice": L("Hands-on exercises: classes and objects", 35, M9_EX),
        "check": L("Knowledge check: classes and objects", 10, M9_QZ),
    },
]
