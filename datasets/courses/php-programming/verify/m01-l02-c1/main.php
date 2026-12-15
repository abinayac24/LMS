<?php
declare(strict_types=1);

// Course metadata constants
const COURSE_CODE = 'PHP-101';
const PASS_MARK = 70;

$student = 'Priya Nair';
$score = 88;

echo 'Course: ', COURSE_CODE, "\n";
printf("Student: %-12s | Score: %d | Passed: %s\n", $student, $score, $score >= PASS_MARK ? 'true' : 'false');
