## Learning objectives

- Apply request handling, validation and escaping to graded exercises, from simple defaults to a rule-driven validator.
- Recognise and fix the typical beginner bugs in form code.

## How to use this lesson

Every exercise is a function that receives the submitted data as an array. Run it with the sample inputs shown; for the browser parts start the built-in server (`php -S localhost:8000`) and open a form that posts to your script.

## Beginner

**B1.** Write `greeting(array $get): string` that returns `Hello, <name>!` using `$get['name']`, or `Hello, guest!` when the name is missing or empty. The output must be HTML-escaped.

**B2.** Write `is_checked(array $post, string $field): bool` for checkboxes.

## Intermediate

**I1.** Write `validate_login(array $post)` that requires a username of 3 to 20 letters or digits (regular expression) and a password of at least 8 characters. Return the list of errors.

**I2.** Write `parse_quantity(mixed $raw): ?int` that accepts positive integers up to 99 (as strings or integers) and returns `null` otherwise.

## Advanced

**A1.** Build a reusable `validate` function that takes `$data` and a rule table (`['age' => ['required', 'int:18:120']]`) and returns the errors for all fields.

## Debugging exercise

```php
$age = $_POST['age'];
if (!filter_var($age, FILTER_VALIDATE_INT)) {
    echo 'Invalid age';
}
```

**What is wrong?** Two bugs: a missing key raises a warning, and `filter_var('0', FILTER_VALIDATE_INT)` returns `0`, which is falsy, so a valid `0` is reported as invalid. Use `$_POST['age'] ?? ''` and compare with `=== false`.

## Real-world scenario: product search page

A shop search page takes `q`, `category` and `page` from the query string. `q` is free text (escape it when you echo it back), `category` must be one of a fixed list and `page` must be a positive integer defaulting to 1. Return the normalised values and a headline such as `Results for "..."`.

#### Example: B1/B2 solution

```php
<?php
declare(strict_types=1);

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function greeting(array $get): string
{
    $name = trim((string) ($get['name'] ?? ''));
    return 'Hello, ' . ($name === '' ? 'guest' : e($name)) . '!';
}

function is_checked(array $post, string $field): bool
{
    return isset($post[$field]);
}

echo greeting([]), "\n", greeting(['name' => ' <b>Eve</b> ']), "\n";
var_dump(is_checked(['news' => 'on'], 'news'), is_checked([], 'news'));
```

Expected output:

```text
Hello, guest!
Hello, &lt;b&gt;Eve&lt;/b&gt;!
bool(true)
bool(false)
```

The escaped name is shown as text even though it contains tags.

#### Example: I1/I2 solution

```php
<?php
declare(strict_types=1);

/** @return list<string> */
function validate_login(array $post): array
{
    $errors = [];
    $user = (string) ($post['username'] ?? '');
    $pass = (string) ($post['password'] ?? '');
    if (preg_match('/^[A-Za-z0-9]{3,20}$/', $user) !== 1) {
        $errors[] = 'Username must be 3-20 letters or digits.';
    }
    if (mb_strlen($pass) < 8) {
        $errors[] = 'Password must be at least 8 characters.';
    }
    return $errors;
}

function parse_quantity(mixed $raw): ?int
{
    $n = filter_var($raw, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 99]]);
    return $n === false ? null : $n;
}

print_r(validate_login(['username' => 'ab', 'password' => 'short']));
print_r(validate_login(['username' => 'asha99', 'password' => 'long-enough']));
var_dump(parse_quantity('12'), parse_quantity(0), parse_quantity('100'), parse_quantity('7x'));
```

Expected output:

```text
Array
(
    [0] => Username must be 3-20 letters or digits.
    [1] => Password must be at least 8 characters.
)
Array
(
)
int(12)
NULL
NULL
NULL
```

The regular expression is anchored with `^` and `$` so the whole string must match. `parse_quantity` returns `null` for anything outside 1 to 99.

#### Example: A1 solution: rule-driven validator

```php
<?php
declare(strict_types=1);

/**
 * Rules: 'required', 'int:min:max', 'max:n', 'email'.
 * @return array<string,string>
 */
function validate(array $data, array $rules): array
{
    $errors = [];
    foreach ($rules as $field => $fieldRules) {
        $value = trim((string) ($data[$field] ?? ''));
        foreach ($fieldRules as $rule) {
            [$name, $a, $b] = array_pad(explode(':', $rule), 3, null);
            $message = match ($name) {
                'required' => $value === '' ? "$field is required" : null,
                'int' => ($value !== '' && filter_var($value, FILTER_VALIDATE_INT, ['options' => ['min_range' => (int) $a, 'max_range' => (int) $b]]) === false)
                    ? "$field must be a whole number from $a to $b" : null,
                'max' => mb_strlen($value) > (int) $a ? "$field must be at most $a characters" : null,
                'email' => ($value !== '' && filter_var($value, FILTER_VALIDATE_EMAIL) === false) ? "$field must be a valid e-mail" : null,
            };
            if ($message !== null) {
                $errors[$field] = $message;
                break;    // first failing rule per field
            }
        }
    }
    return $errors;
}

$rules = ['name' => ['required', 'max:10'], 'age' => ['required', 'int:18:120'], 'mail' => ['email']];
print_r(validate(['name' => 'Bartholomew-Longname', 'age' => '15', 'mail' => 'x@'], $rules));
print_r(validate(['name' => 'Eva', 'age' => '33', 'mail' => ''], $rules));
```

Expected output:

```text
Array
(
    [name] => name must be at most 10 characters
    [age] => age must be a whole number from 18 to 120
    [mail] => mail must be a valid e-mail
)
Array
(
)
```

The rule table is data, so new forms need no new code. `match` returns a message or `null` for every rule; the loop keeps the first failure per field.

#### Example: Scenario solution: search parameters

```php
<?php
declare(strict_types=1);

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function search_params(array $get): array
{
    $q = trim((string) ($get['q'] ?? ''));
    $category = in_array($get['category'] ?? '', ['books', 'games', 'music'], true) ? $get['category'] : 'all';
    $page = filter_var($get['page'] ?? 1, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
    $page = $page === false ? 1 : $page;
    $headline = $q === '' ? 'All items' : 'Results for "' . e($q) . '"';
    return compact('q', 'category', 'page', 'headline');
}

print_r(search_params(['q' => 'php <3', 'category' => 'books', 'page' => '3']));
print_r(search_params(['category' => 'weapons', 'page' => '-4']));
```

Expected output:

```text
Array
(
    [q] => php <3
    [category] => books
    [page] => 3
    [headline] => Results for "php &lt;3"
)
Array
(
    [q] => 
    [category] => all
    [page] => 1
    [headline] => All items
)
```

Unknown categories fall back to `all`, invalid pages to 1, and the headline escapes the search term before echoing it.
