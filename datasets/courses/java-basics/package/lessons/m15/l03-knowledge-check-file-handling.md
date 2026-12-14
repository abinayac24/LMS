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
