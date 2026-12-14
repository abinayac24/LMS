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
