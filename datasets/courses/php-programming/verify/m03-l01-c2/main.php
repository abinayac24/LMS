<?php
declare(strict_types=1);

$year = 2024;
$isLeap = ($year % 4 === 0 && $year % 100 !== 0) || $year % 400 === 0;
echo $year, $isLeap ? " is" : " is not", " a leap year\n";

$year = 1900;
$isLeap = ($year % 4 === 0 && $year % 100 !== 0) || $year % 400 === 0;
echo $year, $isLeap ? " is" : " is not", " a leap year\n";

$year = 2000;
$isLeap = ($year % 4 === 0 && $year % 100 !== 0) || $year % 400 === 0;
echo $year, $isLeap ? " is" : " is not", " a leap year\n";

$username = "";
if ($username) {
    echo "Welcome, $username\n";
} else {
    echo "Please enter a username\n";
}

$form = ["email" => "ana@example.com", "quantity" => "0"];
if (isset($form["email"])) {
    echo "Email given: ", $form["email"], "\n";
}
if (!isset($form["phone"])) {
    echo "No phone number\n";
}
if (empty($form["quantity"])) {
    echo "empty() treats quantity \"0\" as empty\n";
}
