"""Java Basics, modules 13 to 15 (exception handling, collections framework, file handling)."""

from content_a import L

M13_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain what an exception is and read a stack trace,
- handle errors with `try`, `catch` and `finally`,
- distinguish checked and unchecked exceptions,
- throw exceptions and write a custom exception class.

## What is an exception?

An **exception** is an object that represents a problem found while the program runs: dividing by zero, a missing file, a bad number. If nothing handles it, the program stops and prints a **stack trace**.

```java
public class Crash {
    public static void main(String[] args) {
        int[] data = {1, 2, 3};
        System.out.println(data[5]);
    }
}
```

Output (shortened):

```text
Exception in thread "main" java.lang.ArrayIndexOutOfBoundsException: Index 5 out of bounds for length 3
    at Crash.main(Crash.java:4)
```

Read a stack trace from the top: the first line names the exception and message; the next lines show where it happened, with the file and line number.

## try and catch

![Control flow of try, catch and finally](../../files/img/exception-flow.png)

Put risky code in a `try` block and the recovery in `catch`.

```java
public class SafeParse {
    public static void main(String[] args) {
        String text = "abc";
        try {
            int n = Integer.parseInt(text);
            System.out.println("Number: " + n);
        } catch (NumberFormatException e) {
            System.out.println("Not a number: " + text);
        }
        System.out.println("Program continues");
    }
}
```

Output:

```text
Not a number: abc
Program continues
```

When `parseInt` throws, Java jumps straight to the matching `catch`, skipping the rest of the `try` block. The program then carries on.

## Several catch blocks and `finally`

```java
try {
    int result = 10 / divisor;
    System.out.println(result);
} catch (ArithmeticException e) {
    System.out.println("Cannot divide by zero");
} catch (Exception e) {
    System.out.println("Something else went wrong: " + e.getMessage());
} finally {
    System.out.println("Done");
}
```

With `divisor = 0` the output is:

```text
Cannot divide by zero
Done
```

With `divisor = 5` it is:

```text
2
Done
```

The `finally` block **always** runs, whether or not an exception occurred. Use it for clean-up. Order catch blocks from the most specific to the most general; a general `Exception` first would hide the others.

## Try-with-resources

Objects that must be closed (files, scanners) implement `AutoCloseable`. Declare them in the `try (...)` header and Java closes them for you, even if an exception occurs.

```java
try (Scanner in = new Scanner("5 6")) {
    System.out.println(in.nextInt() + in.nextInt());
}
```

Output: `11`

## Checked and unchecked exceptions

- **Unchecked** (`RuntimeException` and its subclasses, such as `NullPointerException`, `IllegalArgumentException`) usually signal programming mistakes. You are not forced to catch them.
- **Checked** (such as `IOException`) signal problems outside the program's control. The compiler **requires** you to catch them or declare them with `throws`.

## Throwing exceptions

Use `throw` to signal a problem in your own code, and `throws` to declare that a method may pass one on.

```java
public class Age {
    static void check(int age) {
        if (age < 0) {
            throw new IllegalArgumentException("Age cannot be negative: " + age);
        }
        System.out.println("Valid age " + age);
    }

    public static void main(String[] args) {
        check(20);
        try {
            check(-3);
        } catch (IllegalArgumentException e) {
            System.out.println("Error: " + e.getMessage());
        }
    }
}
```

Output:

```text
Valid age 20
Error: Age cannot be negative: -3
```

## Custom exceptions

Create your own exception by extending `Exception` (checked) or `RuntimeException` (unchecked).

```java
public class InsufficientFundsException extends Exception {
    public InsufficientFundsException(String message) {
        super(message);
    }
}

public class Wallet {
    private int balance = 50;

    public void spend(int amount) throws InsufficientFundsException {
        if (amount > balance) {
            throw new InsufficientFundsException("Need " + (amount - balance) + " more");
        }
        balance -= amount;
    }
}
```

```java
Wallet w = new Wallet();
try {
    w.spend(80);
} catch (InsufficientFundsException e) {
    System.out.println(e.getMessage());
}
```

Output: `Need 30 more`

## Good practice

- Catch the **most specific** exception you can handle; never leave an empty `catch`.
- Do not use exceptions for normal control flow.
- Give messages that say what went wrong and which value caused it.
- Do not catch an exception unless you can do something useful with it; otherwise let it travel up.

## Key points

- `try` runs risky code, `catch` handles it, `finally` always runs.
- Checked exceptions must be caught or declared; unchecked need not be.
- `throw` raises an exception; `throws` declares one.
'''

M13_EX = r'''
## Exercises

### Exercise 1: safe division
Write `static int safeDivide(int a, int b)` that returns `-1` instead of crashing when `b` is zero.

### Exercise 2: parse with a default
Write `static int parseOrDefault(String s, int fallback)` that returns the number in `s`, or `fallback` if it is not a number.

### Exercise 3: validation
Write `static void setScore(int score)` that throws `IllegalArgumentException` unless the score is between 0 and 100.

### Exercise 4: order of output
What does this print?

```java
try {
    System.out.println("A");
    int x = 1 / 0;
    System.out.println("B");
} catch (ArithmeticException e) {
    System.out.println("C");
} finally {
    System.out.println("D");
}
System.out.println("E");
```

## Worked solutions

**Exercise 1.**

```java
static int safeDivide(int a, int b) {
    try {
        return a / b;
    } catch (ArithmeticException e) {
        return -1;
    }
}
```

`safeDivide(10, 2)` returns `5`; `safeDivide(10, 0)` returns `-1`.

**Exercise 2.**

```java
static int parseOrDefault(String s, int fallback) {
    try {
        return Integer.parseInt(s.trim());
    } catch (NumberFormatException e) {
        return fallback;
    }
}
```

`parseOrDefault(" 42 ", 0)` returns `42`; `parseOrDefault("x", 7)` returns `7`.

**Exercise 3.**

```java
static void setScore(int score) {
    if (score < 0 || score > 100) {
        throw new IllegalArgumentException("Score must be 0 to 100: " + score);
    }
    System.out.println("Score set to " + score);
}
```

`setScore(95)` prints `Score set to 95`; `setScore(120)` throws `IllegalArgumentException: Score must be 0 to 100: 120`.

**Exercise 4.** The output is:

```text
A
C
D
E
```

`B` is skipped because the exception happens first; `finally` (D) runs and the program continues (E).
'''

M13_QZ = r'''
## Knowledge check

1. What is an exception?
2. Which block always runs, even after an exception?
3. Why should specific catch blocks come before general ones?
4. What is the difference between `throw` and `throws`?
5. Which kind of exception must be caught or declared?
6. Name one unchecked exception.
7. What does try-with-resources do?
8. Why is an empty `catch` block a bad idea?

## Answer key

1. An object representing a problem that occurs while the program runs.
2. `finally`.
3. Java uses the first matching catch; a general one placed first would hide the specific ones.
4. `throw` raises an exception; `throws` in a method header declares that it may pass one on.
5. Checked exceptions, such as `IOException`.
6. For example `NullPointerException`, `IllegalArgumentException` or `ArithmeticException`.
7. It closes resources automatically when the block ends, even after an exception.
8. It hides the error, making problems hard to find.
'''

M14_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- choose between `ArrayList`, `HashSet`, `HashMap` and queues,
- add, read, update and remove elements,
- iterate over collections and sort them,
- use generics and wrapper types.

## Why collections?

Arrays have a fixed size. The **collections framework** (`java.util`) provides ready-made structures that grow and shrink and offer many useful methods.

![Main collection types: List, Set, Queue and Map](../../files/img/collections-tree.png)

Collections hold objects, so a list of numbers uses the **wrapper type** `Integer` rather than `int`. The type in angle brackets is a **generic**: `ArrayList<String>` is a list that can hold only strings, and the compiler checks it.

## `ArrayList`: an ordered, growable list

```java
import java.util.ArrayList;
import java.util.List;

public class ListDemo {
    public static void main(String[] args) {
        List<String> names = new ArrayList<>();
        names.add("Ana");
        names.add("Ravi");
        names.add("Mia");
        names.add(1, "Leo");              // insert at index 1
        System.out.println(names);
        System.out.println(names.get(2));
        names.remove("Ravi");
        names.set(0, "Anna");
        System.out.println(names.size());
        System.out.println(names.contains("Mia"));
        System.out.println(names);
    }
}
```

Output:

```text
[Ana, Leo, Ravi, Mia]
Ravi
3
true
[Anna, Leo, Mia]
```

Declare the variable with the interface type (`List`) and create the concrete class (`ArrayList`). That keeps your code flexible.

## Iterating and sorting

```java
List<Integer> nums = new ArrayList<>(List.of(5, 2, 9, 1));
Collections.sort(nums);
System.out.println(nums);
Collections.reverse(nums);
System.out.println(nums);

int total = 0;
for (int n : nums) {
    total += n;
}
System.out.println(total);
System.out.println(Collections.max(nums));
```

(Add `import java.util.Collections;`.)

Output:

```text
[1, 2, 5, 9]
[9, 5, 2, 1]
17
9
```

Never add or remove items from a list inside an enhanced `for` over that same list; that throws `ConcurrentModificationException`. Use an `Iterator` or `removeIf` instead:

```java
nums.removeIf(n -> n % 2 == 0);
System.out.println(nums);
```

Output: `[9, 5, 1]`

## `HashSet`: unique values

A **set** keeps each value at most once and does not promise any order.

```java
Set<String> tags = new HashSet<>();
tags.add("java");
tags.add("code");
tags.add("java");
System.out.println(tags.size());
System.out.println(tags.contains("code"));
```

Output:

```text
2
true
```

Use a set to remove duplicates or to test membership quickly. `TreeSet` keeps its elements sorted; `LinkedHashSet` keeps insertion order.

## `HashMap`: key-value pairs

A **map** stores values under unique keys.

```java
Map<String, Integer> marks = new HashMap<>();
marks.put("Ana", 82);
marks.put("Ravi", 75);
marks.put("Ana", 90);                   // replaces the old value
System.out.println(marks.get("Ana"));
System.out.println(marks.getOrDefault("Zed", 0));
System.out.println(marks.containsKey("Ravi"));
System.out.println(marks.size());

for (Map.Entry<String, Integer> e : marks.entrySet()) {
    System.out.println(e.getKey() + " -> " + e.getValue());
}
```

Output (the order of the last two lines comes from the hash codes of the keys: a `HashMap` promises no particular order, so do not rely on it):

```text
90
0
true
2
Ravi -> 75
Ana -> 90
```

Use `TreeMap` when you need the keys sorted, `LinkedHashMap` when you need insertion order.

## Counting with a map

A classic use: counting how often each word appears.

```java
String[] words = {"a", "b", "a", "c", "a", "b"};
Map<String, Integer> count = new TreeMap<>();
for (String w : words) {
    count.put(w, count.getOrDefault(w, 0) + 1);
}
System.out.println(count);
```

Output: `{a=3, b=2, c=1}`

## Queues and stacks

```java
Queue<String> line = new LinkedList<>();
line.add("first");
line.add("second");
System.out.println(line.poll());        // removes and returns the head
System.out.println(line.peek());        // looks at the head without removing

Deque<Integer> stack = new ArrayDeque<>();
stack.push(1);
stack.push(2);
System.out.println(stack.pop());
```

Output:

```text
first
second
2
```

A queue is first in, first out (FIFO). A stack is last in, first out (LIFO).

## Choosing a collection

| Need | Use |
|------|-----|
| Ordered items, access by position | `ArrayList` |
| No duplicates, fast "is it there?" | `HashSet` |
| Look up a value by a key | `HashMap` |
| Everything sorted | `TreeSet` / `TreeMap` |
| First in, first out | `ArrayDeque` / `LinkedList` as `Queue` |

## Key points

- Collections grow automatically and hold objects (use wrapper types such as `Integer`).
- `List` keeps order and allows duplicates; `Set` has unique values; `Map` stores key-value pairs.
- Declare variables with the interface type; do not change a list while looping over it.
'''

M14_EX = r'''
## Exercises

### Exercise 1: shopping list
Create a `List<String>` with `"milk"`, `"eggs"`, `"bread"`. Remove `"eggs"`, add `"rice"` and print the list.

### Exercise 2: unique numbers
From `{3, 1, 3, 2, 1}`, print how many different numbers there are.

### Exercise 3: word counter
Count how often each word appears in `"to be or not to be"` and print the counts in alphabetical order.

### Exercise 4: students and marks
Store `Ana=82`, `Ravi=75`, `Mia=90` in a `TreeMap`. Print the name of the student with the highest mark.

## Worked solutions

**Exercise 1.**

```java
import java.util.ArrayList;
import java.util.List;

public class Shopping {
    public static void main(String[] args) {
        List<String> items = new ArrayList<>(List.of("milk", "eggs", "bread"));
        items.remove("eggs");
        items.add("rice");
        System.out.println(items);
    }
}
```

Output: `[milk, bread, rice]`

**Exercise 2.**

```java
import java.util.HashSet;
import java.util.Set;

public class Unique {
    public static void main(String[] args) {
        int[] data = {3, 1, 3, 2, 1};
        Set<Integer> set = new HashSet<>();
        for (int n : data) {
            set.add(n);
        }
        System.out.println(set.size());
    }
}
```

Output: `3`

**Exercise 3.**

```java
import java.util.Map;
import java.util.TreeMap;

public class WordCount {
    public static void main(String[] args) {
        Map<String, Integer> count = new TreeMap<>();
        for (String w : "to be or not to be".split(" ")) {
            count.put(w, count.getOrDefault(w, 0) + 1);
        }
        System.out.println(count);
    }
}
```

Output: `{be=2, not=1, or=1, to=2}`

**Exercise 4.**

```java
import java.util.Map;
import java.util.TreeMap;

public class TopStudent {
    public static void main(String[] args) {
        Map<String, Integer> marks = new TreeMap<>();
        marks.put("Ana", 82);
        marks.put("Ravi", 75);
        marks.put("Mia", 90);

        String best = null;
        int bestMark = -1;
        for (Map.Entry<String, Integer> e : marks.entrySet()) {
            if (e.getValue() > bestMark) {
                bestMark = e.getValue();
                best = e.getKey();
            }
        }
        System.out.println(best + " " + bestMark);
    }
}
```

Output: `Mia 90`
'''

M14_QZ = r'''
## Knowledge check

1. What advantage does `ArrayList` have over an array?
2. Why do collections use `Integer` instead of `int`?
3. Which collection keeps only unique values?
4. What does `map.put("Ana", 90)` do if `"Ana"` already exists?
5. What does `getOrDefault` return when the key is missing?
6. Which structure is first in, first out?
7. Why must you not remove items from a list inside an enhanced `for` over it?
8. Which map keeps its keys sorted?

## Answer key

1. It grows and shrinks automatically and has many helper methods.
2. Collections hold objects, and `Integer` is the object (wrapper) type of `int`.
3. A `Set`, for example `HashSet`.
4. It replaces the old value with the new one.
5. The default value you supply.
6. A queue.
7. It throws `ConcurrentModificationException`; use an iterator or `removeIf`.
8. `TreeMap`.
'''

M15_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- read and write text files with `java.nio.file`,
- use `Path`, `Files`, and try-with-resources,
- handle `IOException`,
- parse simple CSV data.

## Paths and files

Modern Java uses the `Path` and `Files` classes from `java.nio.file`. A **path** names a file or folder, for example `notes.txt` (relative to where the program runs) or an absolute path.

All file operations can fail (missing file, no permission), so they throw the **checked** exception `IOException`. You must catch it or declare `throws IOException`.

## Writing a text file

```java
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class WriteDemo {
    public static void main(String[] args) {
        Path file = Path.of("notes.txt");
        List<String> lines = List.of("first line", "second line", "third line");
        try {
            Files.write(file, lines);
            System.out.println("Saved " + lines.size() + " lines");
        } catch (IOException e) {
            System.out.println("Could not write: " + e.getMessage());
        }
    }
}
```

Output: `Saved 3 lines`

`Files.write` creates the file, or replaces it if it exists. A new file `notes.txt` appears in the folder you ran the program from.

## Reading a text file

```java
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class ReadDemo {
    public static void main(String[] args) {
        Path file = Path.of("notes.txt");
        try {
            List<String> lines = Files.readAllLines(file);
            for (String line : lines) {
                System.out.println(line);
            }
        } catch (IOException e) {
            System.out.println("Could not read: " + e.getMessage());
        }
    }
}
```

Output (after running the previous program):

```text
first line
second line
third line
```

`readAllLines` loads the whole file, which is fine for small files. If the file does not exist, an `IOException` (specifically `NoSuchFileException`) is thrown and your `catch` reports it.

## Appending and checking

```java
Files.writeString(file, "fourth line\n", StandardOpenOption.APPEND);   // needs import java.nio.file.StandardOpenOption
System.out.println(Files.exists(file));
System.out.println(Files.size(file) > 0);
```

Output:

```text
true
true
```

Other useful methods: `Files.delete(path)`, `Files.copy(a, b)`, `Files.createDirectories(path)`.

## Reading line by line with `BufferedReader`

For large files read one line at a time instead of loading everything. Try-with-resources closes the reader for you.

```java
import java.io.BufferedReader;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

public class LineByLine {
    public static void main(String[] args) {
        try (BufferedReader reader = Files.newBufferedReader(Path.of("notes.txt"))) {
            String line;
            int count = 0;
            while ((line = reader.readLine()) != null) {
                count++;
            }
            System.out.println("Lines: " + count);
        } catch (IOException e) {
            System.out.println("Problem: " + e.getMessage());
        }
    }
}
```

`readLine()` returns `null` at the end of the file. With the four-line file above the output is `Lines: 4`.

## A small CSV example

CSV stores one record per line with values separated by commas.

```java
List<String> rows = List.of("Ana,82", "Ravi,75", "Mia,90");
int total = 0;
for (String row : rows) {
    String[] parts = row.split(",");
    total += Integer.parseInt(parts[1]);
}
System.out.println("Average: " + total / rows.size());
```

Output: `Average: 82`

When reading real files, always skip blank lines and guard `parseInt` with a `try/catch` so one bad row does not stop the program.

## Good practice

- Always handle or declare `IOException`.
- Close resources with try-with-resources.
- Use relative paths while learning and tell the user where the file was saved.
- Never hard-code a path that exists only on your own computer.

## Key points

- `Files.write` and `Files.readAllLines` handle small text files in one call.
- File operations throw the checked `IOException`.
- Use `BufferedReader` with try-with-resources for large files.
'''

M15_EX = r'''
## Exercises

### Exercise 1: write and read back
Write the names `Ana`, `Ravi`, `Mia` to `names.txt` (one per line), then read the file and print each name in upper case.

### Exercise 2: count lines
Write a program that reads `names.txt` and prints how many lines it has.

### Exercise 3: missing file
Try to read `missing.txt`. Print `File not found` instead of a stack trace.

### Exercise 4: save marks as CSV
Save `Ana,82`, `Ravi,75`, `Mia,90` to `marks.csv`, read it back and print the highest mark.

## Worked solutions

**Exercise 1.**

```java
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class Names {
    public static void main(String[] args) throws IOException {
        Path file = Path.of("names.txt");
        Files.write(file, List.of("Ana", "Ravi", "Mia"));
        for (String name : Files.readAllLines(file)) {
            System.out.println(name.toUpperCase());
        }
    }
}
```

Output:

```text
ANA
RAVI
MIA
```

`throws IOException` on `main` passes the exception up; this is acceptable in small programs.

**Exercise 2.**

```java
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

public class CountLines {
    public static void main(String[] args) throws IOException {
        long count = Files.readAllLines(Path.of("names.txt")).size();
        System.out.println("Lines: " + count);
    }
}
```

Output: `Lines: 3`

**Exercise 3.**

```java
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;

public class Missing {
    public static void main(String[] args) {
        try {
            Files.readAllLines(Path.of("missing.txt"));
        } catch (NoSuchFileException e) {
            System.out.println("File not found");
        } catch (IOException e) {
            System.out.println("Read error: " + e.getMessage());
        }
    }
}
```

Output: `File not found`

`NoSuchFileException` is a subclass of `IOException`, so it must be caught first.

**Exercise 4.**

```java
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class Marks {
    public static void main(String[] args) throws IOException {
        Path file = Path.of("marks.csv");
        Files.write(file, List.of("Ana,82", "Ravi,75", "Mia,90"));
        int best = 0;
        for (String line : Files.readAllLines(file)) {
            int mark = Integer.parseInt(line.split(",")[1]);
            if (mark > best) {
                best = mark;
            }
        }
        System.out.println("Highest: " + best);
    }
}
```

Output: `Highest: 90`
'''

M15_QZ = r'''
## Knowledge check

1. Which package contains `Path` and `Files`?
2. Which exception do file operations throw?
3. What happens if `Files.write` targets a file that already exists?
4. How do you add text to the end of an existing file?
5. What does `BufferedReader.readLine()` return at the end of the file?
6. Why use try-with-resources with readers?
7. Why avoid hard-coded absolute paths?

## Answer key

1. `java.nio.file`.
2. The checked `IOException` (or a subclass of it).
3. The file is replaced, unless you pass an option such as `StandardOpenOption.APPEND`.
4. `Files.writeString(path, text, StandardOpenOption.APPEND)`.
5. `null`.
6. It closes the resource automatically, even if an exception occurs.
7. They exist only on one computer, so the program would fail elsewhere.
'''

MODULES = [
    {
        "n": 13,
        "title": "Exception handling",
        "description": "Handle runtime errors with try, catch and finally, understand checked and unchecked exceptions and create custom exceptions.",
        "learn": [L("Exceptions: try, catch, finally and throw", 45, M13_L1)],
        "practice": L("Hands-on exercises: exception handling", 35, M13_EX),
        "check": L("Knowledge check: exception handling", 10, M13_QZ),
    },
    {
        "n": 14,
        "title": "Collections framework",
        "description": "Store and process groups of objects with ArrayList, HashSet, HashMap, queues and stacks, and choose the right collection.",
        "learn": [L("Lists, sets, maps and queues", 50, M14_L1)],
        "practice": L("Hands-on exercises: collections", 40, M14_EX),
        "check": L("Knowledge check: collections", 10, M14_QZ),
    },
    {
        "n": 15,
        "title": "File handling",
        "description": "Read and write text files with java.nio.file, handle IOException, use try-with-resources and parse simple CSV data.",
        "learn": [L("Reading and writing text files", 40, M15_L1)],
        "practice": L("Hands-on exercises: file handling", 35, M15_EX),
        "check": L("Knowledge check: file handling", 10, M15_QZ),
    },
]
