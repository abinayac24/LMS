## Learning objectives

By the end of this lesson you will be able to:

- structure pure PHP files cleanly using `<?php` and omit closing `?>` tags in pure-code files,
- output formatted lines with `echo`, `print`, and `printf`, and pass command-line arguments cleanly,
- follow PSR-12 readability conventions for indentation, semicolons, and comments.

## Opening `<?php` and omitting closing `?>`

Every PHP block starts with the full tag `<?php`. Never rely on short tags (`<?`), which are disabled on many servers.

A crucial PSR-12 rule surprises newcomers: **in files that contain only PHP code, omit the closing `?>` tag at the end of the file!** Why? Any trailing space or blank line accidentally typed after `?>` immediately gets sent as HTTP output, breaking `header()` redirects and `session_start()` later with *"Cannot modify header information - headers already sent"*. Only write `?>` when switching directly back into HTML markup inside a template.

## Statements, semicolons, comments and output

Every PHP statement ends with a semicolon `;`. Line comments use `// ...` (or `# ...`), multi-line comments use `/* ... */`, and docblocks (`/** ... */`) document functions and classes for IDEs and static analyzers.

- **`echo`**: Fastest way to emit one or multiple comma-separated values (`echo "Name: ", $name, "\n";`); has no return value.
- **`print`**: Accepts one expression and always returns `1` (rarely needed outside expressions).
- **`PHP_EOL`**: Emits the OS line ending (`\n` on Linux/macOS, `\r\n` on Windows), though `\n` works cleanly in terminals and HTTP responses.

## Real-world application and common mistakes

Following PSR-12 conventions (4 spaces for indentation, opening brace on the next line for classes/functions, `camelCase` variables, `UPPER_SNAKE_CASE` constants) lets you jump smoothly into Laravel, Symfony, or Composer libraries. Watch out for missing semicolons (syntax error reported on the *next* line!), misspelled `$variables`, or leaving stray spaces after `?>` in helper files.

#### Example: Tags, echo, printf, constants and PSR-12 style

```php
<?php
declare(strict_types=1);

// Course metadata constants
const COURSE_CODE = 'PHP-101';
const PASS_MARK = 70;

$student = 'Priya Nair';
$score = 88;

echo 'Course: ', COURSE_CODE, "\n";
printf("Student: %-12s | Score: %d | Passed: %s\n", $student, $score, $score >= PASS_MARK ? 'true' : 'false');
```

Expected output:

```text
Course: PHP-101
Student: Priya Nair   | Score: 88 | Passed: true
```

- `echo` accepts comma-separated expressions cleanly without extra string concatenation.
- Omitting the trailing `?>` prevents accidental whitespace output after the script ends.
