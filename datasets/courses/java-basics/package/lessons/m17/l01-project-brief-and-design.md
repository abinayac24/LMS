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
