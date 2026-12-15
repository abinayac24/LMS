<?php
declare(strict_types=1);

$name = "Asha";
$course = ["code" => "PHP-101", "hours" => 70];
$price = 49.5;

echo 'Single: Hello $name\n', "\n";
echo "Double: Hello $name\n";
echo "Course {$course['code']} takes {$course['hours']} hours\n";
echo "Price: \$" . $price . "\n";
echo "Tab\tseparated\tvalues\n";

$line = "Report";
$line .= " for ";
$line .= $name;
echo $line, "\n";
echo "Length of name: " . strlen($name) . "\n";
echo "First letter: {$name[0]}, last letter: {$name[-1]}\n";
