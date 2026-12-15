<?php
declare(strict_types=1);

$first = "  aNIta ";
$last = "sharma";

$cleanFirst = ucfirst(strtolower(trim($first)));
$cleanLast = strtoupper($last);
$full = "$cleanFirst $cleanLast";

echo "| $full |\n";
echo "Characters: " . strlen($full) . "\n";
