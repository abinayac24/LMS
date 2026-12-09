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
