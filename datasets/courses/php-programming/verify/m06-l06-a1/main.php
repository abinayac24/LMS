<?php
declare(strict_types=1);

const EMAIL_PATTERN = '/^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$/';

function cleanName(string $name): string
{
    return ucwords(strtolower(trim($name)));
}

function cleanPhone(string $phone): string
{
    $digits = preg_replace('/\D+/', '', $phone);
    if (strlen($digits) !== 10) {
        return "n/a";
    }
    return substr($digits, 0, 3) . "-" . substr($digits, 3, 3) . "-" . substr($digits, 6);
}

$raw = <<<DATA
  priya NAIR ; Priya.Nair@Example.com ; 555 123 4567
JOHN smith;john.smith@example;555-987-6543

maria garcia ;maria@example.org; (555) 222-3333
  lee wong;LEE.WONG@EXAMPLE.NET;12345
omar ali; omar@@example.com ;555.444.1111
DATA;

$valid = 0;
$invalid = 0;
printf("%-14s %-26s %-13s %s\n", "Name", "Email", "Phone", "Status");
echo str_repeat("=", 62), "\n";
foreach (explode("\n", $raw) as $line) {
    if (trim($line) === "") {
        continue;
    }
    [$name, $email, $phone] = array_map('trim', explode(";", $line));
    $email = strtolower($email);
    $ok = preg_match(EMAIL_PATTERN, $email) === 1;
    $ok ? $valid++ : $invalid++;
    printf("%-14s %-26s %-13s %s\n", cleanName($name), $email, cleanPhone($phone), $ok ? "OK" : "INVALID EMAIL");
}
echo str_repeat("=", 62), "\n";
echo "Valid: $valid, invalid: $invalid\n";
