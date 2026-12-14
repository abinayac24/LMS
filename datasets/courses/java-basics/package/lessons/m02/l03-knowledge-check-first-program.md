## Knowledge check

1. Which command compiles `Hello.java`?
2. Which command runs the compiled class `Hello`?
3. Why must a public class named `Hello` be saved as `Hello.java`?
4. What is the difference between `print` and `println`?
5. What does `%n` do in a `printf` format string?
6. What is wrong with `system.out.println("x");`?
7. Which method does the JVM call first?
8. Give two kinds of problems the compiler reports.

## Answer key

1. `javac Hello.java`
2. `java Hello`
3. The compiler requires a public class to be in a file with the same name.
4. `println` adds a new line after the text; `print` does not.
5. It prints a platform-independent new line.
6. `system` must be `System`: Java is case sensitive.
7. `public static void main(String[] args)`.
8. For example a missing semicolon, a misspelled name (`cannot find symbol`), a type mismatch, or a missing closing brace.
