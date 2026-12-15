<?php
declare(strict_types=1);

$text = "Call 555-0142 or 555-0199. Office: 555-0100.";
$count = preg_match_all('/\d{3}-(\d{4})/', $text, $m);
echo "Found $count numbers: " . implode(", ", $m[0]) . "\n";
echo "Extensions: " . implode(", ", $m[1]) . "\n";

echo preg_replace('/\d{3}-(\d{4})/', 'XXX-$1', $text), "\n";

$tags = preg_split('/[\s,;]+/', " php, web;;backend   api ", -1, PREG_SPLIT_NO_EMPTY);
print_r($tags);

$title = preg_replace_callback('/\b[a-z]/', fn(array $x): string => strtoupper($x[0]), "the art of clean code");
echo $title, "\n";

$spaces = preg_replace('/\s+/', ' ', "too    many\t\tspaces");
echo $spaces, "\n";
