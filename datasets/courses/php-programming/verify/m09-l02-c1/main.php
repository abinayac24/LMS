<?php
declare(strict_types=1);

$path = tempnam(sys_get_temp_dir(), 'csv');
$out = fopen($path, 'w');
fputcsv($out, ['id', 'name', 'note'], ',', '"', '');
fputcsv($out, [1, 'Lee, Ann', 'says "hello"'], ',', '"', '');
fputcsv($out, [2, 'Ravi', "two\nlines"], ',', '"', '');
fclose($out);

echo file_get_contents($path), "---\n";

$in = fopen($path, 'r');
$header = fgetcsv($in, 0, ',', '"', '');
while (($row = fgetcsv($in, 0, ',', '"', '')) !== false) {
    $record = array_combine($header, $row);
    echo $record['id'], ' | ', $record['name'], ' | ', str_replace("\n", '\n', $record['note']), "\n";
}
fclose($in);
unlink($path);
