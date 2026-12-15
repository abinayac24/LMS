<?php
declare(strict_types=1);

$path = tempnam(sys_get_temp_dir(), 'log');
file_put_contents($path, "INFO start\nERROR disk full\nINFO retry\nERROR timeout\nINFO done\n");

$handle = fopen($path, 'r');
if ($handle === false) {
    exit("cannot open\n");
}
$errors = 0;
$lineNo = 0;
while (($line = fgets($handle)) !== false) {
    $lineNo++;
    if (str_starts_with($line, 'ERROR')) {
        $errors++;
        echo "line $lineNo: ", rtrim($line), "\n";
    }
}
fclose($handle);
unlink($path);
echo "$errors error lines out of $lineNo\n";
