<?php
declare(strict_types=1);

function count_lines(string $path): int
{
    $h = @fopen($path, 'r');
    if ($h === false) { return -1; }
    $n = 0;
    while (($line = fgets($h)) !== false) {
        if (trim($line) !== '') { $n++; }
    }
    fclose($h);
    return $n;
}

function save_json(string $path, array $data): bool
{
    return file_put_contents($path, json_encode($data, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR), LOCK_EX) !== false;
}

function load_json(string $path): array
{
    if (!is_file($path)) { return []; }
    return json_decode(file_get_contents($path), true, 512, JSON_THROW_ON_ERROR);
}

$p = tempnam(sys_get_temp_dir(), 'set');
file_put_contents($p, "a\n\nb\n  \nc\n");
echo count_lines($p), ' ', count_lines($p . '.nope'), "\n";
var_dump(save_json($p, ['debug' => true, 'retries' => 3]));
print_r(load_json($p));
print_r(load_json($p . '.nope'));
unlink($p);
