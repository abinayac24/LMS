<?php
declare(strict_types=1);

function csv_to_records(string $path): array
{
    $h = fopen($path, 'r');
    $header = fgetcsv($h, 0, ',', '"', '');
    $out = [];
    while (($row = fgetcsv($h, 0, ',', '"', '')) !== false) {
        if (count($row) === count($header)) { $out[] = array_combine($header, $row); }
    }
    fclose($h);
    return $out;
}

function word_frequencies(string $path): array
{
    $words = preg_split('/[^a-z]+/', strtolower(file_get_contents($path)), -1, PREG_SPLIT_NO_EMPTY);
    $counts = array_count_values($words);
    uksort($counts, fn (string $a, string $b) => [$counts[$b], $a] <=> [$counts[$a], $b]);
    return $counts;
}

$p = tempnam(sys_get_temp_dir(), 'csv');
file_put_contents($p, "id,name\n1,Asha\n2\n3,Ravi\n");
echo json_encode(csv_to_records($p)), "\n";
file_put_contents($p, "the cat and the dog and THE bird");
print_r(word_frequencies($p));
unlink($p);
