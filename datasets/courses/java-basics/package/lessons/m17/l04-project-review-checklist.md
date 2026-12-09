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
