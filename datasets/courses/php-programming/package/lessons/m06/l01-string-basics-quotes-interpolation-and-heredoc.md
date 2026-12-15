## Learning objectives

By the end of this lesson you will be able to:

- choose between single-quoted, double-quoted, heredoc and nowdoc strings,
- insert variables and array elements into strings with interpolation,
- join strings with the concatenation operators `.` and `.=`,
- use escape sequences correctly and read individual characters of a string.

## What a string is in PHP

A **string** is a sequence of bytes. PHP does not store a separate "character" type: one letter is simply a
string of length one. Strings are used for almost everything a web application handles: form input, HTML
output, file contents, JSON, SQL queries and log messages. Because of that, string handling is one of the
most important everyday skills in PHP.

PHP offers four ways to write a string literal. They differ in how they treat variables and backslashes.

| Syntax | Variables replaced? | Escape sequences such as `\n`? | Typical use |
|---|---|---|---|
| `'single quotes'` | No | Only `\'` and `\\` | Fixed text, array keys, SQL with placeholders |
| `"double quotes"` | Yes | Yes (`\n`, `\t`, `\$`, `\"`, `\u{...}`) | Messages that contain values |
| Heredoc `<<<EOT` | Yes | Yes | Multi-line templates (emails, HTML fragments) |
| Nowdoc `<<<'EOT'` | No | No | Multi-line literal text (code samples, raw data) |

## Single and double quotes

In a single-quoted string, what you type is what you get, apart from `\'` (a quote) and `\\` (a backslash):

```php
echo 'Total: $price\n';   // prints: Total: $price\n   (literally)
echo "Total: $price\n";   // prints the value of $price and then a newline
```

Double quotes understand escape sequences:

| Sequence | Meaning |
|---|---|
| `\n` | New line |
| `\t` | Tab |
| `\\` | One backslash |
| `\$` | A literal dollar sign |
| `\"` | A double quote |
| `\u{1F600}` | A Unicode code point written as UTF-8 |

## Interpolation

Interpolation means PHP replaces a variable name inside a double-quoted string or heredoc with its value.
Simple variables work directly. For array elements, object properties or anything ambiguous, wrap the
expression in curly braces: `{$expression}`.

```php
$name = "Asha";
$scores = ["math" => 91];
echo "Hello $name";              // Hello Asha
echo "Math: {$scores['math']}";  // Math: 91
echo "{$name}s are here";        // Ashas are here (braces end the name clearly)
```

Without braces, `"$names are here"` would look for a variable called `$names`. The braces form is always
safe, so many teams use it everywhere.

Function calls are **not** interpolated: `"Total: count($items)"` prints the words literally. Compute the
value first, or use concatenation.

## Concatenation

The dot operator `.` joins two strings. `.=` appends to an existing variable, which is the usual way to
build a longer text piece by piece:

```php
$line = "Name: " . $name;
$line .= " (student)";
```

Numbers are converted to strings automatically when concatenated: `"Age: " . 21` gives `"Age: 21"`. Be
careful with the precedence of `.` and arithmetic: since PHP 8, `+` and `-` bind tighter than `.`, so
`"Sum: " . 2 + 3` evaluates `2 + 3` first and prints `Sum: 5`. Parentheses still make the intent clearer.

## Heredoc and nowdoc

A heredoc starts with `<<<` followed by an identifier and ends with the same identifier on its own line.
Since PHP 7.3 the closing identifier may be indented; that indentation is removed from every line of the
body, so you can keep heredocs aligned with your code.

```php
$html = <<<HTML
    <p>Welcome, {$user['name']}!</p>
    HTML;
```

A nowdoc uses quotes around the identifier (`<<<'TXT'`) and behaves like a single-quoted string: no
interpolation and no escapes. It is perfect for text that contains many `$` signs.

## Accessing characters and length

`strlen()` returns the number of **bytes**. For plain English text that is also the number of letters. You can
read one byte with an index, starting at 0, and negative indexes count from the end:

```php
$word = "PHP8";
echo $word[0];    // P
echo $word[-1];   // 8
```

For text with accents or non-Latin letters (UTF-8), one visible character can use several bytes. The next
lesson shows the `mb_` functions for that case.

#### Example: Quotes and interpolation

```php
<?php
declare(strict_types=1);

$name = "Asha";
$course = ["code" => "PHP-101", "hours" => 70];
$price = 49.5;

echo 'Single: Hello $name\n', "\n";
echo "Double: Hello $name\n";
echo "Course {$course['code']} takes {$course['hours']} hours\n";
echo "Price: \$" . $price . "\n";
echo "Tab\tseparated\tvalues\n";

$line = "Report";
$line .= " for ";
$line .= $name;
echo $line, "\n";
echo "Length of name: " . strlen($name) . "\n";
echo "First letter: {$name[0]}, last letter: {$name[-1]}\n";
```

Expected output:

```text
Single: Hello $name\n
Double: Hello Asha
Course PHP-101 takes 70 hours
Price: $49.5
Tab	separated	values
Report for Asha
Length of name: 4
First letter: A, last letter: a
```

- The single-quoted string prints `$name` and `\n` literally; the newline after it comes from the separate `"\n"` argument (`echo` accepts several arguments separated by commas).
- `"Double: Hello $name\n"` replaces `$name` with `Asha` and ends the line.
- Array elements inside a string need braces: `{$course['code']}`.
- `\$` prints a dollar sign; the float `49.5` is converted to the string `49.5` by concatenation.
- `\t` inserts real tab characters between the words.
- `.=` appends to `$line` twice, building `Report for Asha`.
- `strlen` counts 4 bytes; `$name[0]` and `$name[-1]` read the first and last characters.

#### Example: Heredoc and nowdoc templates

```php
<?php
declare(strict_types=1);

$order = ["id" => 1042, "customer" => "Ravi", "total" => 89.9];

$email = <<<MAIL
    Dear {$order['customer']},
    your order #{$order['id']} has been received.
    Amount due: {$order['total']} EUR
    MAIL;

$raw = <<<'TXT'
    Variables like $order stay as written here.
    Even \n is not an escape.
    TXT;

echo $email, "\n";
echo "---\n";
echo $raw, "\n";
```

Expected output:

```text
Dear Ravi,
your order #1042 has been received.
Amount due: 89.9 EUR
---
Variables like $order stay as written here.
Even \n is not an escape.
```

- `<<<MAIL` opens a heredoc; the closing `MAIL;` is indented by four spaces, so four spaces are removed from every body line.
- Inside the heredoc, `{$order['customer']}` and the other expressions are interpolated just as in double quotes.
- `<<<'TXT'` (quoted identifier) is a nowdoc: `$order` and `\n` are printed exactly as typed.
- Neither template ends with a newline of its own, so the program adds `"\n"` after each `echo`.

## Common mistakes

- **Expecting variables in single quotes.** `'Hello $name'` never interpolates. Use double quotes or concatenation.
- **Forgetting braces around array elements with quoted keys.** `"$row['name']"` is a parse error; write `"{$row['name']}"`.
- **Using `+` to join strings.** `"3" + "4"` is the number `7`, and `"a" + "b"` throws a `TypeError`. Use `.`.
- **Writing text after the heredoc closing identifier on the same line** other than `;`, `,` or `)`. The closer must end the heredoc cleanly.
- **Confusing bytes and characters.** `strlen("café")` is 5, not 4, because `é` uses two bytes in UTF-8.

## Key points

- Single quotes are literal; double quotes and heredocs interpolate and understand escapes.
- Use `{$expr}` for anything more complex than a plain variable.
- Build long text with `.=`; use heredoc for multi-line templates and nowdoc for raw text.
