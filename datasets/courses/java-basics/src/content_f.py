"""Java Basics, modules 16 and 17 (basic problem-solving exercises, final practical project)."""

from content_a import L

M16_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- break a problem into small steps before writing code,
- apply a repeatable method: understand, plan, code, test,
- solve six classic beginner problems with the tools from modules 1 to 15.

## A method for solving problems

Programmers rarely write the answer straight away. They follow steps:

1. **Understand.** Restate the problem in your own words. What is the input? What is the output? Write one or two examples by hand.
2. **Plan.** Write the steps in plain language (pseudocode) or as comments. Decide which loop, condition or collection you need.
3. **Code.** Turn the plan into a small method. Keep each method to one job.
4. **Test.** Run the examples. Then try the edge cases: zero, one item, an empty string, a negative number.
5. **Improve.** Remove repetition and give things clear names.

If you are stuck, make the problem smaller. Solve it for one item, then for many.

## Problem 1: FizzBuzz

*Print the numbers from 1 to 15. For multiples of 3 print `Fizz`, for multiples of 5 print `Buzz`, and for multiples of both print `FizzBuzz`.*

Plan: loop from 1 to 15; test the "both" case first because it also matches the other two.

```java
public class FizzBuzz {
    public static void main(String[] args) {
        for (int i = 1; i <= 15; i++) {
            if (i % 15 == 0) {
                System.out.println("FizzBuzz");
            } else if (i % 3 == 0) {
                System.out.println("Fizz");
            } else if (i % 5 == 0) {
                System.out.println("Buzz");
            } else {
                System.out.println(i);
            }
        }
    }
}
```

Output (one value per line):

```text
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
```

## Problem 2: palindrome

*Check whether a word reads the same forwards and backwards, ignoring upper and lower case.*

Plan: lower-case the word, compare characters from both ends moving inwards.

```java
public class PalindromeCheck {
    static boolean isPalindrome(String text) {
        String s = text.toLowerCase();
        int left = 0;
        int right = s.length() - 1;
        while (left < right) {
            if (s.charAt(left) != s.charAt(right)) {
                return false;
            }
            left++;
            right--;
        }
        return true;
    }

    public static void main(String[] args) {
        System.out.println(isPalindrome("Level"));
        System.out.println(isPalindrome("Java"));
        System.out.println(isPalindrome("a"));
    }
}
```

Output:

```text
true
false
true
```

Edge cases: a single letter (and an empty string) is a palindrome; the loop simply does not run.

## Problem 3: prime numbers

*Print all prime numbers up to 20.*

Plan: a number is prime if it is at least 2 and has no divisor from 2 up to its square root. Write a helper method and call it in a loop.

```java
public class Primes {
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

    public static void main(String[] args) {
        StringBuilder sb = new StringBuilder();
        for (int n = 1; n <= 20; n++) {
            if (isPrime(n)) {
                sb.append(n).append(' ');
            }
        }
        System.out.println(sb.toString().trim());
    }
}
```

Output: `2 3 5 7 11 13 17 19`

## Problem 4: reverse the words

*Reverse the order of the words in a sentence.*

Plan: split on spaces, walk the array from the end, join with spaces.

```java
public class ReverseWords {
    static String reverseWords(String sentence) {
        String[] words = sentence.trim().split(" ");
        StringBuilder sb = new StringBuilder();
        for (int i = words.length - 1; i >= 0; i--) {
            sb.append(words[i]);
            if (i > 0) {
                sb.append(' ');
            }
        }
        return sb.toString();
    }

    public static void main(String[] args) {
        System.out.println(reverseWords("java is fun"));
    }
}
```

Output: `fun is java`

## Problem 5: sum of digits

*Add the digits of a positive whole number.*

Plan: the last digit is `n % 10`; remove it with `n / 10`; repeat until `n` is 0.

```java
public class DigitSum {
    static int digitSum(int n) {
        int sum = 0;
        while (n > 0) {
            sum += n % 10;
            n /= 10;
        }
        return sum;
    }

    public static void main(String[] args) {
        System.out.println(digitSum(2749));
    }
}
```

Output: `22`

## Problem 6: character frequency

*Count how many times each letter appears in a word.*

Plan: use a map from character to count; a `TreeMap` prints the keys in order.

```java
import java.util.Map;
import java.util.TreeMap;

public class Frequency {
    public static void main(String[] args) {
        String word = "banana";
        Map<Character, Integer> count = new TreeMap<>();
        for (char c : word.toCharArray()) {
            count.put(c, count.getOrDefault(c, 0) + 1);
        }
        System.out.println(count);
    }
}
```

Output: `{a=3, b=1, n=2}`

## Debugging tips

- Print intermediate values with `System.out.println` to see what the program really does.
- Read the compiler message and fix the **first** error; later ones are often side effects.
- Check loop bounds: `<` versus `<=` is the most common off-by-one mistake.
- Test small inputs by hand and compare with the program's output.

## Key points

- Understand, plan, code, test: in that order.
- Small methods with one job are easier to test.
- Always test edge cases, not only the happy path.
'''

M16_EX = r'''
## Exercises

Solve each problem using the method from the lesson: write an example by hand, plan the steps, code, then test with the edge cases listed.

### Exercise 1: sum of 1 to N
Return the sum of the numbers from 1 to `n`. Test with `n = 10` (expected 55) and `n = 0` (expected 0).

### Exercise 2: count vowels
Count the vowels in a sentence, ignoring case. Test with `"Hello World"` (expected 3) and `""` (expected 0).

### Exercise 3: second largest
Find the second largest value of an int array. Test with `{5, 9, 2, 7}` (expected 7).

### Exercise 4: multiplication table
Print the table of 7 from `7 x 1 = 7` to `7 x 5 = 35`.

### Exercise 5: Armstrong numbers
A three-digit number is an Armstrong number if the sum of the cubes of its digits equals the number (153 = 1 + 125 + 27). Print every Armstrong number between 100 and 999.

### Exercise 6: anagram check
Decide whether two words are anagrams of each other (same letters, any order). Test with `"listen"` and `"silent"` (true) and `"java"` and `"vava"` (false).

## Worked solutions

**Exercise 1.**

```java
static int sumTo(int n) {
    int sum = 0;
    for (int i = 1; i <= n; i++) {
        sum += i;
    }
    return sum;
}
```

`sumTo(10)` returns `55`; `sumTo(0)` returns `0` because the loop does not run.

**Exercise 2.**

```java
static int countVowels(String text) {
    int count = 0;
    for (char c : text.toLowerCase().toCharArray()) {
        if ("aeiou".indexOf(c) >= 0) {
            count++;
        }
    }
    return count;
}
```

`countVowels("Hello World")` returns `3` (e, o, o); `countVowels("")` returns `0`.

**Exercise 3.**

```java
static int secondLargest(int[] data) {
    int largest = Integer.MIN_VALUE;
    int second = Integer.MIN_VALUE;
    for (int value : data) {
        if (value > largest) {
            second = largest;
            largest = value;
        } else if (value > second && value < largest) {
            second = value;
        }
    }
    return second;
}
```

`secondLargest(new int[]{5, 9, 2, 7})` returns `7`. Trace: 5 gives largest 5; 9 gives second 5, largest 9; 2 changes nothing; 7 becomes second.

**Exercise 4.**

```java
public class Table {
    public static void main(String[] args) {
        for (int i = 1; i <= 5; i++) {
            System.out.println("7 x " + i + " = " + (7 * i));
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

**Exercise 5.**

```java
public class Armstrong {
    public static void main(String[] args) {
        for (int n = 100; n <= 999; n++) {
            int a = n / 100;
            int b = (n / 10) % 10;
            int c = n % 10;
            if (a * a * a + b * b * b + c * c * c == n) {
                System.out.println(n);
            }
        }
    }
}
```

Output:

```text
153
370
371
407
```

**Exercise 6.**

```java
import java.util.Arrays;

static boolean isAnagram(String a, String b) {
    char[] x = a.toLowerCase().toCharArray();
    char[] y = b.toLowerCase().toCharArray();
    Arrays.sort(x);
    Arrays.sort(y);
    return Arrays.equals(x, y);
}
```

`isAnagram("listen", "silent")` returns `true`; `isAnagram("java", "vava")` returns `false`. Sorting both words puts the letters in the same order when, and only when, they are anagrams.

## Stretch challenge

Pick any exercise and make it interactive: read the input with `Scanner`, validate it with `try/catch` and print a friendly message for invalid input.
'''

M16_QZ = r'''
## Knowledge check

1. List the four main steps for solving a problem.
2. Why write an example by hand before coding?
3. What is an edge case? Give two examples.
4. In FizzBuzz, why must the "multiple of 15" check come first?
5. Why does a prime test only need to check divisors up to the square root?
6. What is an off-by-one error?
7. What is the simplest way to see what a program is really doing?

## Answer key

1. Understand, plan, code, test (then improve).
2. It clarifies the input and expected output and gives you a test to check against.
3. An unusual or extreme input, such as zero, an empty string, a single item or a negative number.
4. Otherwise a multiple of 15 would match the "multiple of 3" branch and never print FizzBuzz.
5. If a number has a divisor larger than its square root, it also has a matching smaller one, so checking the smaller range is enough.
6. A loop or index that is wrong by one, for example `<` where `<=` was needed.
7. Print intermediate values with `System.out.println`.
'''

M17_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- read a short written brief and turn it into requirements,
- design a program as a few small classes,
- plan the build in stages that you can test one at a time.

## The project: Student Grade Tracker

In this final project you build a **console application** that records students and their marks, calculates averages and letter grades, finds the top student, and saves the data to a file. It uses almost everything from the course: classes, encapsulation, collections, exceptions, file handling, methods and loops.

### Requirements

The program must:

1. Add a student by name.
2. Add a mark (0 to 100) to an existing student.
3. Show a report listing every student with their average and grade.
4. Show the student with the highest average.
5. Save all data to a file and load it again when the program starts.
6. Never crash on bad input: show a friendly message instead.

Grades: average of 90 or more is `A`, 75 or more is `B`, 60 or more is `C`, anything lower is `D`.

### Not required

No graphical interface, no database and no third-party libraries. Everything uses the Java standard library.

## Design

Break the program into three small classes. Each has one job.

| Class | Responsibility |
|-------|----------------|
| `Student` | Holds a name and a list of marks; calculates the average and the grade. |
| `GradeBook` | Holds all students (a `TreeMap` by name); adds, finds, reports, saves and loads. |
| `Main` | Shows the menu, reads input with `Scanner` and calls the grade book. |

Why this split? `Student` and `GradeBook` contain the rules and know nothing about the keyboard, so you can test them without typing. `Main` is the only class that talks to the user.

### Menu

```text
1. Add student
2. Add mark
3. Show report
4. Show top student
5. Save
0. Exit
```

### Data file format

One student per line, name first and then the marks, separated by commas:

```text
Ana,80,90,85
Ravi,70,65
```

A student with no marks is stored as just the name.

## Build plan

Build and test in stages. Do not write everything at once.

1. **Stage 1: `Student`.** Fields, constructor, `addMark` (reject marks outside 0 to 100), `average`, `grade`. Test it from a temporary `main`.
2. **Stage 2: `GradeBook` in memory.** `addStudent`, `find`, `report`, `top`. Test again with a temporary `main`.
3. **Stage 3: `Main` menu.** A loop that reads the choice, with `try/catch` around number input.
4. **Stage 4: files.** `save` and `load` with `java.nio.file`.
5. **Stage 5: review.** Test the edge cases from the checklist in the review lesson.

Create all three classes in one folder (`GradeTracker`) so they share a package, and compile them together: `javac *.java`, then `java Main`.

## Key points

- Turn the brief into a numbered requirements list first.
- Give each class one clear job; keep input and output out of the model classes.
- Build and test in small stages.
'''

M17_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- implement the three classes of the Student Grade Tracker,
- connect them with a console menu,
- save and load data with `java.nio.file`.

## Stage 1: the `Student` class

Save as `Student.java`.

```java
import java.util.ArrayList;
import java.util.List;

public class Student {
    private final String name;
    private final List<Integer> marks = new ArrayList<>();

    public Student(String name) {
        if (name == null || name.isBlank()) {
            throw new IllegalArgumentException("Name cannot be empty");
        }
        this.name = name.trim();
    }

    public String getName() {
        return name;
    }

    public List<Integer> getMarks() {
        return marks;
    }

    public void addMark(int mark) {
        if (mark < 0 || mark > 100) {
            throw new IllegalArgumentException("Mark must be between 0 and 100");
        }
        marks.add(mark);
    }

    public double average() {
        if (marks.isEmpty()) {
            return 0;
        }
        int sum = 0;
        for (int m : marks) {
            sum += m;
        }
        return (double) sum / marks.size();
    }

    public String grade() {
        double avg = average();
        if (avg >= 90) {
            return "A";
        } else if (avg >= 75) {
            return "B";
        } else if (avg >= 60) {
            return "C";
        }
        return "D";
    }
}
```

Quick test (temporary `main`): a student with marks 80, 90 and 85 has average `85.0` and grade `B`.

## Stage 2: the `GradeBook` class

Save as `GradeBook.java`. It keeps the rules; it never reads the keyboard.

```java
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class GradeBook {
    private final Map<String, Student> students = new TreeMap<>();

    public void addStudent(String name) {
        Student s = new Student(name);
        if (students.containsKey(s.getName())) {
            throw new IllegalArgumentException("Student already exists: " + s.getName());
        }
        students.put(s.getName(), s);
    }

    public Student find(String name) {
        Student s = students.get(name.trim());
        if (s == null) {
            throw new IllegalArgumentException("No such student: " + name.trim());
        }
        return s;
    }

    public List<String> report() {
        List<String> lines = new ArrayList<>();
        for (Student s : students.values()) {
            lines.add(s.getName() + ": " + String.format("%.1f", s.average()) + " (" + s.grade() + ")");
        }
        return lines;
    }

    public Student top() {
        Student best = null;
        for (Student s : students.values()) {
            if (best == null || s.average() > best.average()) {
                best = s;
            }
        }
        return best;
    }

    public void save(Path file) throws IOException {
        List<String> lines = new ArrayList<>();
        for (Student s : students.values()) {
            StringBuilder line = new StringBuilder(s.getName());
            for (int m : s.getMarks()) {
                line.append(',').append(m);
            }
            lines.add(line.toString());
        }
        Files.write(file, lines);
    }

    public void load(Path file) throws IOException {
        students.clear();
        if (!Files.exists(file)) {
            return;                              // first run: nothing to load
        }
        for (String line : Files.readAllLines(file)) {
            if (line.isBlank()) {
                continue;
            }
            String[] parts = line.split(",");
            Student s = new Student(parts[0]);
            for (int i = 1; i < parts.length; i++) {
                s.addMark(Integer.parseInt(parts[i].trim()));
            }
            students.put(s.getName(), s);
        }
    }
}
```

`top()` returns `null` when there are no students, so the caller must check.

## Stage 3: the `Main` class and menu

Save as `Main.java`. It is the only class that prints menus and reads input.

```java
import java.io.IOException;
import java.nio.file.Path;
import java.util.Scanner;

public class Main {
    private static final Path DATA_FILE = Path.of("grades.csv");

    public static void main(String[] args) {
        GradeBook book = new GradeBook();
        try {
            book.load(DATA_FILE);
        } catch (IOException | RuntimeException e) {
            System.out.println("Could not load saved data: " + e.getMessage());
        }

        Scanner in = new Scanner(System.in);
        boolean running = true;
        while (running) {
            printMenu();
            String choice = in.nextLine().trim();
            try {
                switch (choice) {
                    case "1" -> {
                        System.out.print("Student name: ");
                        book.addStudent(in.nextLine());
                        System.out.println("Student added.");
                    }
                    case "2" -> {
                        System.out.print("Student name: ");
                        String name = in.nextLine();
                        System.out.print("Mark (0-100): ");
                        int mark = Integer.parseInt(in.nextLine().trim());
                        book.find(name).addMark(mark);
                        System.out.println("Mark added.");
                    }
                    case "3" -> {
                        for (String line : book.report()) {
                            System.out.println(line);
                        }
                    }
                    case "4" -> {
                        if (book.top() == null) {
                            System.out.println("No students yet.");
                        } else {
                            System.out.println("Top student: " + book.top().getName());
                        }
                    }
                    case "5" -> {
                        book.save(DATA_FILE);
                        System.out.println("Saved to " + DATA_FILE);
                    }
                    case "0" -> running = false;
                    default -> System.out.println("Please choose 0 to 5.");
                }
            } catch (NumberFormatException e) {
                System.out.println("That is not a valid number.");
            } catch (IllegalArgumentException e) {
                System.out.println("Error: " + e.getMessage());
            } catch (IOException e) {
                System.out.println("File problem: " + e.getMessage());
            }
        }
        System.out.println("Goodbye!");
    }

    private static void printMenu() {
        System.out.println();
        System.out.println("1. Add student");
        System.out.println("2. Add mark");
        System.out.println("3. Show report");
        System.out.println("4. Show top student");
        System.out.println("5. Save");
        System.out.println("0. Exit");
        System.out.print("Choice: ");
    }
}
```

Notes on the design:

- `NumberFormatException` is a subclass of `IllegalArgumentException`, so its `catch` comes first.
- The `switch` uses the arrow form from module 5.
- Reading with `nextLine()` everywhere avoids the leftover-newline problem you met in module 3.

## Compile and run

```text
javac Student.java GradeBook.java Main.java
java Main
```

## Sample session

Typed input is marked with `>`:

```text
1. Add student
2. Add mark
3. Show report
4. Show top student
5. Save
0. Exit
Choice: > 1
Student name: > Ana
Student added.
```

After adding Ana with marks 80, 90 and 85 and Ravi with marks 70 and 65, choosing option 3 prints:

```text
Ana: 85.0 (B)
Ravi: 67.5 (C)
```

Option 4 prints `Top student: Ana`. A mark of `abc` prints `That is not a valid number.`, a mark of `150` prints `Error: Mark must be between 0 and 100`, and an unknown name prints `Error: No such student: Zed`. After option 5 the file `grades.csv` contains:

```text
Ana,80,90,85
Ravi,70,65
```

## Key points

- Models (`Student`, `GradeBook`) hold the rules; `Main` handles the user.
- Validation throws `IllegalArgumentException`; the menu loop catches it and keeps running.
- Data is saved as simple CSV and loaded at start-up.
'''

M17_EX = r'''
## Extension tasks

When your tracker works, extend it. Each task practises a different skill. Do them in any order, and test after each one.

### Task 1: remove a student
Add menu option `6. Remove student`. Add `removeStudent(String name)` to `GradeBook` that throws `IllegalArgumentException` if the student does not exist.

### Task 2: highest and lowest mark
Add methods `highest()` and `lowest()` to `Student` and show them in the report, for example `Ana: 85.0 (B) high 90 low 80`.

### Task 3: sort by average
Add menu option `7. Ranking` that lists students from the highest to the lowest average. Hint: copy the students into a `List<Student>` and sort it with `Comparator.comparingDouble(Student::average).reversed()`.

### Task 4: grade distribution
Count how many students have each grade and print, for example, `A=1 B=1 C=0 D=0`. Hint: use a `Map<String, Integer>`.

### Task 5: rename the data file
Let the user type the file name for Save, with `grades.csv` as the default when they just press Enter.

### Task 6: unit-style checks
Write a second class `SelfCheck` with a `main` method that creates a `GradeBook` and prints `PASS` or `FAIL` for at least five checks, such as "a student with marks 80, 90 and 85 has grade B" and "a mark of 101 is rejected".

## Worked solution for Task 1

In `GradeBook`:

```java
public void removeStudent(String name) {
    if (students.remove(name.trim()) == null) {
        throw new IllegalArgumentException("No such student: " + name.trim());
    }
}
```

In the menu switch in `Main`:

```java
case "6" -> {
    System.out.print("Student name: ");
    book.removeStudent(in.nextLine());
    System.out.println("Student removed.");
}
```

Remember to add `6. Remove student` to `printMenu` and to change the default message to `Please choose 0 to 6.`

## Worked solution for Task 4

```java
public Map<String, Integer> gradeCounts() {
    Map<String, Integer> counts = new TreeMap<>();
    for (String g : new String[]{"A", "B", "C", "D"}) {
        counts.put(g, 0);
    }
    for (Student s : students.values()) {
        counts.put(s.grade(), counts.get(s.grade()) + 1);
    }
    return counts;
}
```

With Ana (B) and Ravi (C), printing the map gives `{A=0, B=1, C=1, D=0}`.
'''

M17_QZ = r'''
## Project review checklist

Use this list to review your own work before you call the project finished. Tick each item only after you have tested it.

### Functionality
- [ ] I can add a student; adding the same name twice shows an error.
- [ ] I can add a mark; 0 and 100 are accepted; -1 and 101 are rejected.
- [ ] The report shows every student with a one-decimal average and the correct grade.
- [ ] A student with no marks shows `0.0 (D)` and does not crash anything.
- [ ] "Top student" works with no students, one student and several students.
- [ ] Saving then restarting the program restores all students and marks.

### Robustness
- [ ] Typing letters where a number is expected shows a message and returns to the menu.
- [ ] An unknown student name shows a message, not a stack trace.
- [ ] A missing `grades.csv` on the first run does not crash the program.
- [ ] A blank student name is rejected.

### Code quality
- [ ] Each class has one clear job; `Student` and `GradeBook` never read the keyboard.
- [ ] Fields are `private`; changes go through methods that validate.
- [ ] Names of classes, methods and variables say what they mean.
- [ ] There is no repeated code that could be a method.
- [ ] No empty `catch` blocks; every message tells the user what to do.

## Reflection questions

1. Which part of the project was hardest, and how did you solve it?
2. Which course module did you use the most?
3. What would you change if the program had to handle 10,000 students?
4. How would you test `GradeBook` without typing at the keyboard?

## Answer notes

1. Answers vary. A good answer names the problem, what you tried and what worked.
2. Answers vary. Most solutions rely on classes, collections, exceptions and files.
3. A `TreeMap` already finds a student quickly; the main costs would be loading the whole file at start-up and printing a very long report. You could load lazily, page the report, or move to a database.
4. Because `GradeBook` has no input or output code, you can write a small class (or a unit test) that creates a `GradeBook`, calls its methods and checks the returned values.

## What next?

You have completed Java Basics. Good next steps are: unit testing with JUnit, build tools such as Maven or Gradle, the Streams API, and a database with JDBC. The official tutorials linked in the first lesson of each module are a reliable place to continue.
'''

MODULES = [
    {
        "n": 16,
        "title": "Basic problem-solving exercises",
        "description": "Learn a repeatable method for solving problems and apply it to six classic beginner problems, then practise on six more.",
        "learn": [L("Solving problems step by step", 55, M16_L1)],
        "practice": L("Hands-on exercises: problem solving", 60, M16_EX),
        "check": L("Knowledge check: problem solving", 10, M16_QZ),
    },
    {
        "n": 17,
        "title": "Final practical project",
        "description": "Build a complete console application, a Student Grade Tracker, using classes, collections, exceptions and file handling.",
        "sections": (
            ("Plan and build", "Understand the brief, design the classes and implement the project in stages."),
            ("Extend", "Extension tasks that add features and practise new skills."),
            ("Review", "Check your work against a checklist and reflect on what you learned."),
        ),
        "learn": [L("Project brief and design", 35, M17_L1), L("Build the Student Grade Tracker", 90, M17_L2)],
        "practice": L("Extension tasks", 60, M17_EX),
        "check": L("Project review checklist", 20, M17_QZ),
    },
]
