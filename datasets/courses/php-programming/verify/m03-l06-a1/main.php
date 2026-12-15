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
