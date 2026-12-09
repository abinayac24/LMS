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
