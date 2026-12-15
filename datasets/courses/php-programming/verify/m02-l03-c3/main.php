<?php
declare(strict_types=1);

$age = 20;
$hasTicket = true;
var_dump($age >= 18 && $hasTicket);
var_dump(!$hasTicket || $age > 65);
var_dump(true xor true);

$stock = 0;
echo $stock > 0 ? "In stock" : "Sold out", "\n";

$settings = ["theme" => "dark", "pageSize" => 0];
$theme = $settings["theme"] ?? "light";
$lang = $settings["lang"] ?? "en";
echo "$theme $lang\n";
echo "pageSize with ?: ", $settings["pageSize"] ?: 20, "\n";
echo "pageSize with ?? ", $settings["pageSize"] ?? 20, "\n";

$settings["lang"] ??= "fr";
$settings["theme"] ??= "light";
echo $settings["lang"], " ", $settings["theme"], "\n";

echo 2 + 3 * 4 ** 2, "\n";
echo (2 + 3) * 4, "\n";
echo 2 ** 3 ** 2, "\n";

$ok = false or true;
var_dump($ok);
$ok = (false || true);
var_dump($ok);
