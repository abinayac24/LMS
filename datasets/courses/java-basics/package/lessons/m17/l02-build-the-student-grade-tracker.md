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
