<?php
declare(strict_types=1);

$celsius = 25;
$fahrenheit = $celsius * 9 / 5 + 32;
$kelvin = $celsius + 273.15;

echo "$celsius C = $fahrenheit F\n";
echo "$celsius C = $kelvin K\n";
