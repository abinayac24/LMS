<?php
declare(strict_types=1);

$file = "  Annual-Report_2026.PDF  ";
$clean = strtolower(trim($file));
echo "Clean name: [$clean]\n";

var_dump(str_ends_with($clean, ".pdf"));
var_dump(strpos($clean, "annual"));
var_dump(strpos($clean, "budget"));

$year = substr($clean, -8, 4);
echo "Year: $year\n";

$slug = str_replace(["_", "."], ["-", "-"], $clean);
echo "Slug: $slug\n";
echo "Hyphens: " . substr_count($slug, "-") . "\n";

$title = ucwords(str_replace("-", " ", substr($clean, 0, 13)));
echo "Title: $title\n";
