## Learning objectives

- Combine string functions, formatting and regular expressions in one realistic program.

This assignment brings the module together. Read the brief, write your own solution, then compare it with
the reference solution.

## Assignment: Contact list cleaner and report

A club exported its member list as text: one member per line in the form `name;email;phone`. The data is
messy: extra spaces, inconsistent capitalisation, phone numbers with spaces, dots or brackets, and some
invalid emails. Write a program that cleans every line and prints an aligned report with a summary.

### Requirements

1. Store the raw data in a heredoc inside the program (at least 6 lines, including at least one invalid email and one blank line).
2. Skip blank lines. Split each line with `explode(';', ...)` and trim every field.
3. Format the name in title case (`ucwords(strtolower(...))`).
4. Lower-case the email and validate it with a regular expression; mark invalid ones.
5. Keep only the digits of the phone number and format 10-digit numbers as `XXX-XXX-XXXX`; otherwise show `n/a`.
6. Print an aligned table with `printf` (name, email, phone, status) and a summary line with valid and invalid counts.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct parsing and trimming of all fields | 20 |
| Name and email normalisation | 15 |
| Regular expression validation of emails | 20 |
| Phone number cleaning and formatting | 20 |
| Aligned, readable output with printf | 15 |
| Code quality: functions, naming, strict types | 10 |

### Hints

- `preg_replace('/\D+/', '', $phone)` keeps only digits.
- `substr` splits the 10 digits into 3, 3 and 4.
- A simple email pattern is `/^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$/`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Contact report

```php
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
```

Expected output:

```text
Name           Email                      Phone         Status
==============================================================
Priya Nair     priya.nair@example.com     555-123-4567  OK
John Smith     john.smith@example         555-987-6543  INVALID EMAIL
Maria Garcia   maria@example.org          555-222-3333  OK
Lee Wong       lee.wong@example.net       n/a           OK
Omar Ali       omar@@example.com          555-444-1111  INVALID EMAIL
==============================================================
Valid: 3, invalid: 2
```

- The heredoc holds the raw data including a blank line, which is skipped with `trim($line) === ""`.
- `array_map('trim', explode(";", $line))` trims every field at once; the three values are unpacked into variables.
- `cleanName` normalises case, `cleanPhone` strips every non-digit with `\D+` and formats only 10-digit numbers.
- The email pattern requires a dot and at least two letters after the domain name, so `john.smith@example` and the double `@` fail.
- The ternary `$ok ? $valid++ : $invalid++` updates the right counter; `printf` widths keep the columns aligned.
