"""Module 1: Getting Started with PHP 8."""

from h import A, C, L, MOD, Q, links

L1 = L(
    "What PHP Is, Installing PHP 8.3 and Running Your First Script",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what PHP does on a server and when PHP 8 is chosen for backend and full-stack web projects,
- install PHP 8.3+ on Windows, macOS, or Linux (standalone CLI or via XAMPP/Laragon) and verify `php -v`,
- create and execute PHP scripts from both the command line (`php main.php`) and PHP's built-in development server (`php -S localhost:8000`).

## Why PHP powers so much of the web

PHP ("PHP: Hypertext Preprocessor") is a server-side scripting language designed specifically for web backends, dynamic HTML rendering, JSON APIs, and CLI automation. Modern PHP 8.x differs dramatically from older PHP 5 scripts: it offers JIT compilation, strict scalar/return type declarations, union types, attributes, enums, `match` expressions, and Composer package management.

When a browser requests `/profile.php`, the web server invokes PHP to execute the `.php` file, talk to a database or session store, and emit HTML or JSON bytes back over HTTP. The visitor never downloads your `.php` source code.

## Installing PHP 8.3 and Composer

- **Windows**: Download the official VS16 x64 Thread-Safe ZIP from Windows PHP Downloads, unzip to `C:\php`, enable `php_openssl` and `php_pdo_sqlite` in `php.ini`, and add `C:\php` to `PATH`. Alternatively install **Laragon** or **XAMPP** for bundled Apache + MySQL + phpMyAdmin.
- **macOS**: Run `brew install php composer` with Homebrew, then verify `php -v`.
- **Linux (Ubuntu/Debian)**: Run `sudo apt update && sudo apt install php-cli php-sqlite3 php-mysql php-mbstring composer`.

For learning and automated verification, run scripts directly with **`php hello.php`**. For browser testing later in the course, launch PHP's built-in server inside your project folder: **`php -S localhost:8000`**.

## Real-world application and common mistakes

Backend APIs, WordPress plugins, Laravel microservices, and CLI workers start cleanly from reproducible CLI + Composer environments (`composer.json`). Always check `php -v` and `php -m` first when debugging missing extensions.

Common mistakes:
- Double-clicking a `.php` file in a file manager expecting a browser to execute it directly without running `php` or a local server.
- Forgetting to open a fresh terminal after adding PHP to `PATH` on Windows.
- Confusing `php -S localhost:8000` (local development only) with production web servers like Nginx + PHP-FPM or Apache.
""",
    code=[
        C(
            "Hello PHP 8 and runtime banner",
            r"""<?php
declare(strict_types=1);

echo "Welcome to PHP-101!\n";
printf("PHP major.minor: %d.%d\n", PHP_MAJOR_VERSION, PHP_MINOR_VERSION);
echo "Operating family: " . PHP_OS_FAMILY . "\n";
echo "Running via CLI SAPI? " . (PHP_SAPI === 'cli' ? 'yes' : 'no') . "\n";
""",
            output=r"""
Welcome to PHP-101!
PHP major.minor: 8.3
Operating family: Linux
Running via CLI SAPI? yes
""",
            explain=r"""
- `declare(strict_types=1);` activates strict type checks at function boundaries (covered in Module 4).
- `PHP_MAJOR_VERSION`, `PHP_MINOR_VERSION`, `PHP_OS_FAMILY`, and `PHP_SAPI` are built-in constants identifying your runtime.
""",
        ),
    ],
    links=links("install", "install_win", "install_mac", "install_unix", "cli", "webserver", "brocode", "fcc"),
)

L2 = L(
    "PHP Tags, `echo` vs `print`, Comments and Coding Style",
    45,
    r"""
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
""",
    code=[
        C(
            "Tags, echo, printf, constants and PSR-12 style",
            r"""<?php
declare(strict_types=1);

// Course metadata constants
const COURSE_CODE = 'PHP-101';
const PASS_MARK = 70;

$student = 'Priya Nair';
$score = 88;

echo 'Course: ', COURSE_CODE, "\n";
printf("Student: %-12s | Score: %d | Passed: %s\n", $student, $score, $score >= PASS_MARK ? 'true' : 'false');
""",
            output=r"""
Course: PHP-101
Student: Priya Nair   | Score: 88 | Passed: true
""",
            explain=r"""
- `echo` accepts comma-separated expressions cleanly without extra string concatenation.
- Omitting the trailing `?>` prevents accidental whitespace output after the script ends.
""",
        ),
    ],
    links=links("syntax", "psr12", "constants"),
)

PRACTICE = L(
    "Practice: First PHP Scripts and Debugging Syntax Errors",
    45,
    r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write standalone CLI PHP scripts producing aligned multi-line output cleanly,
- spot and fix classic PHP starter syntax errors (missing `$`, missing `;`, mismatched quotes, misplaced closing `?>`),
- verify calculations and text formatting deterministically using `printf` and `number_format`.

## Exercise 1 (beginner): Personal welcome card

Print a clean boxed banner showing a developer name, language version (`PHP 8`), target hours, and daily pace using `str_repeat` and `printf`.

## Exercise 2 (intermediate): Quick invoice receipt

Given item unit price `$price = 29.50`, quantity `$qty = 3`, and 8% tax rate, compute subtotal, tax, and formatted grand total with two decimals (`number_format(..., 2)`).

## Exercise 3 (debugging): Four classic starter mistakes

Spot why the broken snippet below fails in PHP 8:
```php
<?php
name = "Asha"           // BUG 1: missing $ before variable name AND missing ;
echo 'Hello $name\n';   // BUG 2: single quotes do not expand $name or \n
```
Always start variable names with `$`, terminate every statement with `;`, and use double quotes `"..."` whenever you want variable interpolation or `\n` newlines!

## Exercise 4 (advanced): Real-world system diagnostics summary

Format a concise environment diagnostic report showing strict types check (`get_debug_type`), memory usage formatted cleanly, and server vs CLI mode check without leaking environment secrets.

## Walkthrough and checks

Before running the solutions below, notice how `str_repeat('-', 38)` builds clean divider rules, `number_format($val, 2)` pads trailing decimal zeroes consistently, and keeping all pure PHP files free of trailing `?>` ensures zero accidental header corruption when you scale up to web endpoints in Module 7.
""",
    code=[
        C(
            "Solutions 1, 2 & 4: welcome banner, receipt math and safe diagnostics",
            r"""<?php
declare(strict_types=1);

// Ex 1: Welcome card
$divider = str_repeat('-', 34);
echo $divider . "\n";
printf("| %-30s |\n", "Learner: Bilal Khan");
printf("| %-30s |\n", "Track  : PHP 8 Backend");
echo $divider . "\n";

// Ex 2: Receipt calculation
$unitPrice = 29.50;
$qty = 3;
$subtotal = $unitPrice * $qty;
$tax = $subtotal * 0.08;
$total = $subtotal + $tax;
echo "Subtotal: $" . number_format($subtotal, 2) . "\n";
echo "Tax (8%): $" . number_format($tax, 2) . "\n";
echo "Total   : $" . number_format($total, 2) . "\n";

// Ex 4: Safe diagnostics
$mode = PHP_SAPI;
echo "Mode: $mode | Type check: " . get_debug_type($total) . "\n";
""",
            output=r"""
----------------------------------
| Learner: Bilal Khan            |
| Track  : PHP 8 Backend         |
----------------------------------
Subtotal: $88.50
Tax (8%): $7.08
Total   : $95.58
Mode: cli | Type check: float
""",
            explain=r"""
- `number_format($val, 2)` formats floats cleanly to two fixed decimal places (`88.50`).
- `get_debug_type($total)` returns `'float'` cleanly in PHP 8.
""",
        ),
    ],
    after=r"""
## How to work through these exercises

Attempt each exercise on your own before reading the walkthrough. Write the smallest script that produces the requested output, run it from the terminal, and only then improve it. When the output differs from what you expected, do not guess: print the intermediate values with `var_dump()` and compare them with your mental model, because finding where the two differ is the actual skill being practised. Keep your solutions; later modules reuse several of these small scripts, and comparing your first and second attempt after a week is a good measure of progress.
""",
    links=links("cli", "syntax"),
)

QUIZ = L(
    "Quiz: Getting Started with PHP 8",
    20,
    r"""
## Learning objectives

Check your readiness with PHP 8 installation commands, PHP tags, output statements, and beginner syntax rules.

## Instructions

Answer all six questions from memory before checking the detailed Answer Key. Pay close attention to why PSR-12 omits closing tags and why double quotes differ from single quotes.
""",
    quiz=[
        Q(
            "mcq",
            "Which command launches PHP's built-in development web server on port 8000 inside the current folder?",
            1,
            "`php -S localhost:8000` serves requests locally for development testing.",
            options=["php --serve 8000", "php -S localhost:8000", "php run http:8000", "composer server"],
        ),
        Q(
            "truefalse",
            "According to PSR-12, a file containing only PHP code should omit the closing `?>` tag at the bottom.",
            True,
            "Omitting `?>` prevents accidental trailing whitespace from being sent to the browser before HTTP headers or sessions start.",
        ),
        Q(
            "mcq",
            "What happens when you write `echo 'Total: $price\\n';` with single quotes in PHP?",
            2,
            "Single-quoted strings keep `$price` and `\\n` literal; double quotes interpolate variables and escape sequences.",
            options=["It prints the value of $price and a newline", "It triggers a syntax error", "It prints the literal text Total: $price\\n", "It evaluates $price as 0"],
        ),
        Q(
            "debug",
            "A script prints `Parse error: syntax error, unexpected token \"echo\" on line 5` when line 5 is completely valid. Where is the bug usually located?",
            "Check the previous non-empty line (line 4) for a missing semicolon `;` or unclosed quote/bracket.",
            "PHP reports the error only when the parser reaches the next unexpected token.",
        ),
        Q(
            "short",
            "What is the difference between `echo` and `print` in PHP?",
            "`echo` takes multiple comma-separated expressions and has no return value, whereas `print` takes one argument and always returns `1`.",
            "Most PHP codebases standardize on `echo` or `printf`.",
        ),
        Q(
            "fill",
            "Every variable name in PHP begins with the ____ character (symbol name or symbol).",
            "$",
            "Variables always begin with `$`, e.g. `$userName`.",
        ),
    ],
)

ASSIGN = L(
    "Assignment: Environment Card & CLI Cost Estimator",
    45,
    r"""
## Learning objectives

- combine PHP constants, variables, `printf` formatting, and arithmetic cleanly inside a strict-typed CLI script,
- build aligned column output using `str_repeat` and `number_format`,
- follow PSR-12 conventions without closing `?>` tags.

## Design notes and edge cases

Write a standalone CLI PHP 8 script that acts as a **Cloud Hosting Cost Estimator**:
1. Define constants for hourly VM rate (`0.085`), hourly storage rate per GB (`0.002`), and monthly hours (`730`).
2. Calculate monthly compute cost, storage cost (`120` GB), subtotal, 18% GST/tax, and grand total cleanly.
3. Print an aligned receipt table showing every item, hourly/unit rate, hours/units, and formatted dollar total (`number_format(..., 2)`), plus your PHP runtime environment line (`PHP_MAJOR_VERSION . '.' . PHP_MINOR_VERSION`, `PHP_SAPI`).
4. Ensure clean zero-warning execution with `declare(strict_types=1);`.
""",
    after=r"""
## Submission checklist

Before you submit, run the script from a clean terminal using the exact command shown in the brief and compare the output with the examples line by line. Check that every requirement in the list is visible in your code, that unusual inputs (empty values, zero, very large numbers) either work or fail with a clear message, and that your variable names and comments would make sense to a colleague opening the file for the first time. Then read the reference solution only to compare design decisions, not to copy it.
""",
    assignment=A(
        "Cloud hosting cost estimator CLI script",
        "Create a strict-typed PHP 8 CLI script calculating and formatting a monthly cloud hosting cost breakdown.",
        [
            "Enable `declare(strict_types=1);` at the top and omit the trailing `?>` tag.",
            "Use `const` for unit rates (`VM_HOURLY = 0.085`, `GB_HOURLY = 0.002`, `MONTH_HOURS = 730`, `TAX_RATE = 0.18`).",
            "Compute VM cost, storage cost (`120` GB), tax, and grand total accurately.",
            "Format aligned output cleanly using `printf` and `number_format(..., 2)`.",
        ],
        [
            ("Strict types & PSR-12 file structure", 20),
            ("Accurate constants & arithmetic", 30),
            ("Aligned printf & number_format receipt", 30),
            ("Zero warnings & clean runtime info", 20),
        ],
        ["Multiply `$gbHours = $storageGb * MONTH_HOURS` before multiplying by `GB_HOURLY`."],
        C(
            "Cloud hosting cost estimator reference solution",
            r"""<?php
declare(strict_types=1);

const VM_HOURLY = 0.085;
const GB_HOURLY = 0.002;
const MONTH_HOURS = 730;
const TAX_RATE = 0.18;

$vmCount = 2;
$storageGb = 120;

$vmCost = $vmCount * VM_HOURLY * MONTH_HOURS;
$storageCost = $storageGb * GB_HOURLY * MONTH_HOURS;
$subtotal = $vmCost + $storageCost;
$tax = $subtotal * TAX_RATE;
$grandTotal = $subtotal + $tax;

$rule = str_repeat('=', 48) . "\n";
echo $rule;
printf("Cloud Cost Estimate (PHP %d.%d CLI)\n", PHP_MAJOR_VERSION, PHP_MINOR_VERSION);
echo $rule;
printf("%-26s %10s\n", "Item", "Monthly ($)");
echo str_repeat('-', 48) . "\n";
printf("%-26s %10s\n", "Compute (2 VMs x 730h)", number_format($vmCost, 2));
printf("%-26s %10s\n", "Storage (120 GB x 730h)", number_format($storageCost, 2));
printf("%-26s %10s\n", "Subtotal", number_format($subtotal, 2));
printf("%-26s %10s\n", "Tax (18%)", number_format($tax, 2));
echo str_repeat('-', 48) . "\n";
printf("%-26s %10s\n", "Grand Total", number_format($grandTotal, 2));
echo $rule;
""",
            output=r"""
================================================
Cloud Cost Estimate (PHP 8.3 CLI)
================================================
Item                       Monthly ($)
------------------------------------------------
Compute (2 VMs x 730h)         124.10
Storage (120 GB x 730h)        175.20
Subtotal                       299.30
Tax (18%)                       53.87
------------------------------------------------
Grand Total                    353.17
================================================
""",
            explain=r"""
- `number_format($val, 2)` aligns decimal output cleanly inside right-aligned `printf` `%10s` columns.
""",
        ),
    ),
)

MODULE = MOD(
    "Getting Started with PHP 8",
    "Installing PHP 8.3 and Composer, CLI vs built-in server, PHP tags, output statements, comments and PSR-12 basics.",
    [L1, L2],
    PRACTICE,
    QUIZ,
    ASSIGN,
    concepts_title="Setup and PHP syntax",
    concepts_desc="Installing PHP 8.3, running CLI scripts, PHP tags and PSR-12 formatting.",
)
