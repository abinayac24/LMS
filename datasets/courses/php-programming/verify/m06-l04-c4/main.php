<?php
declare(strict_types=1);

function normaliseCode(string $raw): ?string
{
    $code = strtoupper(str_replace("_", "-", trim($raw)));
    if (preg_match('/^([A-Z]{2})-?(\d{1,4})$/', $code, $m) !== 1) {
        return null;
    }
    return $m[1] . "-" . str_pad($m[2], 4, "0", STR_PAD_LEFT);
}

$raw = [" ab-12 ", "AB_0034", "ab12", "XY-7", "bad code"];
foreach ($raw as $value) {
    $code = normaliseCode($value);
    printf("%-10s => %s\n", "'" . $value . "'", $code ?? "REJECTED");
}
