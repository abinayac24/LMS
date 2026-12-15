<?php
declare(strict_types=1);

$status = 404;
$message = match ($status) {
    200, 201 => "OK",
    301, 302 => "Redirect",
    404 => "Not found",
    500 => "Server error",
    default => "Unknown",
};
echo "$status: $message\n";

$score = 82;
$grade = match (true) {
    $score >= 90 => "A",
    $score >= 75 => "B",
    $score >= 60 => "C",
    default => "F",
};
echo "Grade: $grade\n";

echo match ("1") {
    1 => "int one",
    "1" => "string one",
}, "\n";

$size = "XL";
try {
    $price = match ($size) {
        "S" => 10,
        "M" => 12,
        "L" => 14,
    };
    echo "Price: $price\n";
} catch (UnhandledMatchError $e) {
    echo get_class($e), ": ", $e->getMessage(), "\n";
}
