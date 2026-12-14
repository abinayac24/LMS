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
