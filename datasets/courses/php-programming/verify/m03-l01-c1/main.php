<?php
declare(strict_types=1);

$score = 78;

if ($score >= 90) {
    $grade = "A";
} elseif ($score >= 75) {
    $grade = "B";
} elseif ($score >= 60) {
    $grade = "C";
} else {
    $grade = "F";
}
echo "Score $score gives grade $grade\n";

if ($score >= 60) {
    echo "Result: pass\n";
    if ($score >= 75) {
        echo "Eligible for the merit list\n";
    }
} else {
    echo "Result: fail\n";
}
