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
