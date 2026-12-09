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
