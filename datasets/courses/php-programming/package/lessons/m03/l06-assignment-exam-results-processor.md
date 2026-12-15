## Learning objectives

- Combine loops, conditions and `match` to process a data set and produce a report.
- Handle invalid data without stopping the whole program.

## Assignment: Exam Results Processor

Write `results.php`. It starts with this data (name => score):

```php
$students = ["Asha" => 91, "Ben" => 58, "Carlos" => 76, "Dina" => 64, "Eli" => 45, "Fatima" => 88, "Gita" => 105];
```

Valid scores are 0 to 100. For every student with a valid score, print the name, the score, the grade and
whether they passed. Grades: 90+ A, 75+ B, 60+ C, 50+ D, below 50 F; every grade except F is a pass. Invalid
scores must be reported and skipped. Finally print a summary: number of valid scores, passes, fails, the highest
and lowest score with the student's name, the average with two decimals, and how many students got each grade.

Expected output:

```text
Asha      91  A  pass
Ben       58  D  pass
Carlos    76  B  pass
Dina      64  C  pass
Eli       45  F  fail
Fatima    88  B  pass
Gita: invalid score 105, skipped
Valid scores: 6
Passed: 5, failed: 1
Highest: Asha (91)
Lowest: Eli (45)
Average: 70.33
Grades: A=1 B=2 C=1 D=1 F=1
```

### Requirements

1. Use `foreach` with keys to walk the students.
2. Skip invalid scores with `continue` and print a message for them.
3. Compute the grade with `match (true)`.
4. Track highest and lowest score and the student who has it while looping (no sorting functions).
5. Count grades in an array such as `$gradeCounts = ["A" => 0, ...]`.
6. Print the student lines with `printf("%-8s %3d  %s  %s\n", ...)` and the summary exactly as shown.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Loop over all students with correct handling of invalid scores | 20 |
| Correct grade and pass/fail for each student using match | 20 |
| Correct counts, highest, lowest and average | 25 |
| Grade distribution counted and printed correctly | 15 |
| Output format matches exactly | 10 |
| Code quality: strict types, clear names, no repeated code | 10 |

### Hints

- Start `$highest` at -1 and `$lowest` at 101 so the first valid score replaces both.
- Compute the average only after the loop: `$sum / $validCount`.
- `$gradeCounts[$grade]++` increments the counter for that grade.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: results.php

```php
<?php
declare(strict_types=1);

$students = ["Asha" => 91, "Ben" => 58, "Carlos" => 76, "Dina" => 64, "Eli" => 45, "Fatima" => 88, "Gita" => 105];

$gradeCounts = ["A" => 0, "B" => 0, "C" => 0, "D" => 0, "F" => 0];
$validCount = 0;
$passed = 0;
$sum = 0;
$highest = -1;
$highestName = "";
$lowest = 101;
$lowestName = "";

foreach ($students as $name => $score) {
    if ($score < 0 || $score > 100) {
        echo "$name: invalid score $score, skipped\n";
        continue;
    }

    $grade = match (true) {
        $score >= 90 => "A",
        $score >= 75 => "B",
        $score >= 60 => "C",
        $score >= 50 => "D",
        default => "F",
    };
    $isPass = $grade !== "F";
    printf("%-8s %3d  %s  %s\n", $name, $score, $grade, $isPass ? "pass" : "fail");

    $validCount++;
    $sum += $score;
    $gradeCounts[$grade]++;
    if ($isPass) {
        $passed++;
    }
    if ($score > $highest) {
        $highest = $score;
        $highestName = $name;
    }
    if ($score < $lowest) {
        $lowest = $score;
        $lowestName = $name;
    }
}

echo "Valid scores: $validCount\n";
echo "Passed: $passed, failed: ", $validCount - $passed, "\n";
echo "Highest: $highestName ($highest)\n";
echo "Lowest: $lowestName ($lowest)\n";
echo "Average: ", number_format($sum / $validCount, 2), "\n";

$line = "Grades:";
foreach ($gradeCounts as $grade => $count) {
    $line .= " $grade=$count";
}
echo $line, "\n";
```

Expected output:

```text
Asha      91  A  pass
Ben       58  D  pass
Carlos    76  B  pass
Dina      64  C  pass
Eli       45  F  fail
Fatima    88  B  pass
Gita: invalid score 105, skipped
Valid scores: 6
Passed: 5, failed: 1
Highest: Asha (91)
Lowest: Eli (45)
Average: 70.33
Grades: A=1 B=2 C=1 D=1 F=1
```

- The invalid-score check runs first; `continue` skips Gita without affecting any totals.
- `match (true)` turns the score into a grade with the ranges ordered from highest to lowest.
- `printf` pads the name to 8 characters and the score to 3, so the columns line up.
- Highest and lowest start outside the valid range, so the first valid student sets both.
- The average 422 / 6 = 70.333... is shown with two decimals.
- The grade line is built with `.=` in a second loop over `$gradeCounts`.
