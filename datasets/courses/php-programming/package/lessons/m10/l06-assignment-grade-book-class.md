## Learning objectives

- Design a small set of cooperating classes with encapsulated state.
- Validate input in constructors and methods.
- Produce a formatted report from objects.

Read the brief, write your solution as one script, and test it with the scenario in the requirements before you
look at the reference solution.

## Assignment: Grade Book

A teacher wants a small grade book for one course. Students are identified by a roll number. Each student can
receive several marks (0 to 100). The teacher needs averages, letter grades, the top student and a printed report.
Model this with classes: a `Student` with private marks, and a `GradeBook` that owns the students.

### Requirements

1. `Student` has promoted readonly `roll` (string) and `name` (string), a private array of marks and methods `addMark(int $mark)`, `average(): float` (0.0 when no marks) and `letter(): string`.
2. `addMark` rejects marks outside 0..100 with an `InvalidArgumentException` whose message names the mark.
3. Letter grades use class constants for the thresholds: A for an average of at least 85, B for at least 70, C for at least 50, otherwise F.
4. `GradeBook` keeps students in a private array keyed by roll number; `enrol()` refuses a duplicate roll number with an exception; `mark(string $roll, int $mark)` refuses an unknown roll number.
5. `GradeBook::top(): ?Student` returns the student with the highest average (null when empty).
6. `GradeBook::report(): string` returns one line per student, sorted by roll number, with average to one decimal and the letter, followed by a class average line.
7. The script enrols three students, records marks, demonstrates every validation error (caught and printed) and prints the report and the top student.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Student class: encapsulation, average and letter grades with constants | 25 |
| Validation of marks, duplicate and unknown roll numbers | 20 |
| GradeBook: storage, top student, sorted report | 25 |
| Correct, readable output for the scenario | 15 |
| Code quality: types, strict_types, naming, no duplicated logic | 15 |

### Hints

- Store marks as `int[]`; `array_sum($marks) / count($marks)` gives the average (guard against zero marks).
- `ksort()` sorts an array by key, which gives you the roll-number order for the report.
- Keep the letter thresholds in constants like `private const A = 85;` and check them from the highest down.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Grade book reference solution

```php
<?php
declare(strict_types=1);

class Student
{
    private const A = 85;
    private const B = 70;
    private const C = 50;

    /** @var int[] */
    private array $marks = [];

    public function __construct(
        public readonly string $roll,
        public readonly string $name,
    ) {
    }

    public function addMark(int $mark): void
    {
        if ($mark < 0 || $mark > 100) {
            throw new InvalidArgumentException("Mark $mark is outside 0..100");
        }
        $this->marks[] = $mark;
    }

    public function average(): float
    {
        return $this->marks === [] ? 0.0 : array_sum($this->marks) / count($this->marks);
    }

    public function letter(): string
    {
        $avg = $this->average();
        return match (true) {
            $avg >= self::A => 'A',
            $avg >= self::B => 'B',
            $avg >= self::C => 'C',
            default => 'F',
        };
    }
}

class GradeBook
{
    /** @var array<string, Student> */
    private array $students = [];

    public function __construct(public readonly string $course)
    {
    }

    public function enrol(Student $s): void
    {
        if (isset($this->students[$s->roll])) {
            throw new InvalidArgumentException("Roll number {$s->roll} is already enrolled");
        }
        $this->students[$s->roll] = $s;
    }

    public function mark(string $roll, int $mark): void
    {
        if (!isset($this->students[$roll])) {
            throw new InvalidArgumentException("Unknown roll number $roll");
        }
        $this->students[$roll]->addMark($mark);
    }

    public function top(): ?Student
    {
        $best = null;
        foreach ($this->students as $s) {
            if ($best === null || $s->average() > $best->average()) {
                $best = $s;
            }
        }
        return $best;
    }

    public function report(): string
    {
        $sorted = $this->students;
        ksort($sorted);
        $lines = ["Report for {$this->course}"];
        $sum = 0.0;
        foreach ($sorted as $s) {
            $lines[] = sprintf('%-4s %-8s %5.1f  %s', $s->roll, $s->name, $s->average(), $s->letter());
            $sum += $s->average();
        }
        $classAvg = $sorted === [] ? 0.0 : $sum / count($sorted);
        $lines[] = sprintf('Class average: %.1f', $classAvg);
        return implode("\n", $lines) . "\n";
    }
}

$book = new GradeBook('PHP-101');
$book->enrol(new Student('R03', 'Chen'));
$book->enrol(new Student('R01', 'Amara'));
$book->enrol(new Student('R02', 'Bilal'));

foreach ([['R01', 92], ['R01', 81], ['R02', 64], ['R02', 70], ['R03', 45], ['R03', 58]] as [$roll, $mark]) {
    $book->mark($roll, $mark);
}

$attempts = [
    fn () => $book->mark('R02', 105),
    fn () => $book->mark('R09', 50),
    fn () => $book->enrol(new Student('R01', 'Someone')),
];
foreach ($attempts as $attempt) {
    try {
        $attempt();
    } catch (InvalidArgumentException $e) {
        echo 'Error: ', $e->getMessage(), "\n";
    }
}

echo $book->report();
$top = $book->top();
echo 'Top student: ', $top?->name ?? 'none', "\n";
```

Expected output:

```text
Error: Mark 105 is outside 0..100
Error: Unknown roll number R09
Error: Roll number R01 is already enrolled
Report for PHP-101
R01  Amara     86.5  A
R02  Bilal     67.0  C
R03  Chen      51.5  C
Class average: 68.3
Top student: Amara
```

- Marks are private to `Student`; the only way in is `addMark()`, which validates the range.
- `letter()` uses `match (true)` to test the constant thresholds from highest to lowest.
- `GradeBook` keys students by roll number, which makes duplicate detection and lookup a single `isset()`.
- `report()` sorts a copy of the array with `ksort` (arrays are copied on assignment, objects inside are shared).
- The error scenarios are wrapped in arrow functions so one loop can try each and print the message.
- Class average: (86.5 + 67 + 51.5) / 3 = 68.33, printed as 68.3. `$top?->name` uses the null-safe operator.
