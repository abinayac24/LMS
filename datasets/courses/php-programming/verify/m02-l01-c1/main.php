<?php
declare(strict_types=1);

$name = "Asha";
$age = 21;
$height = 1.68;
$isStudent = true;
$nickname = null;

echo "Name: $name\n";
echo "Age next year: " . ($age + 1) . "\n";
var_dump($age);
var_dump($height);
var_dump($isStudent);
var_dump($nickname);
var_dump($name);
echo gettype($height), "\n";
echo get_debug_type($height), "\n";
