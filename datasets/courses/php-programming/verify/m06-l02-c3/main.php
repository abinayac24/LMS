<?php
declare(strict_types=1);

$name = "Zoë Müller";
echo "strlen:    " . strlen($name) . "\n";
echo "mb_strlen: " . mb_strlen($name) . "\n";
echo "mb_substr: " . mb_substr($name, 0, 3) . "\n";
echo "upper:     " . mb_strtoupper($name) . "\n";
echo "initials:  " . mb_substr($name, 0, 1) . mb_substr($name, mb_strpos($name, " ") + 1, 1) . "\n";
