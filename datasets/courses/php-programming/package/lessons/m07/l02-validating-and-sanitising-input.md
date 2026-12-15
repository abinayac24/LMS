## Learning objectives

By the end of this lesson you will be able to:

- explain the difference between validation, sanitising and escaping,
- validate text, numbers, e-mail addresses and choices with `filter_var` and explicit rules,
- collect all validation errors and report them together,
- keep the user's input in the form after a failed submission.

## Never trust the client

Anything in a request can be forged: a script can send any value for any field, and browser-side checks such as `required` or `type="email"` only help honest users. **Server-side validation is mandatory.** Three terms are often mixed up:

- **Validation** decides whether the input is acceptable (is it a valid e-mail, is the age between 18 and 120?). Rejected input is returned to the user with an error message.
- **Sanitising** changes the input to make it acceptable (trimming spaces, removing non-digits). Use it carefully: silently altering data can hide mistakes.
- **Escaping** protects a particular *output context* (HTML, SQL, shell). It is done when the data is output, not when it is received, and is covered in the next lesson.

## Rules for every field

Decide for each field: is it required, which type is expected, what length or range is allowed, and which values are legal. Convert early to the real type (`(int)`, `filter_var(..., FILTER_VALIDATE_INT)`) so later code does not deal with strings. Prefer **allow lists** (`in_array($value, ['small', 'medium', 'large'], true)`) over deny lists, and always pass `true` as the third argument of `in_array` to compare strictly.

## filter_var

`filter_var($value, FILTER_VALIDATE_EMAIL)` returns the value when it is valid and `false` otherwise; `FILTER_VALIDATE_INT` accepts options such as `min_range` and `max_range` and returns the integer. Use `FILTER_NULL_ON_FAILURE` with booleans to tell `false` from invalid. Remember that `filter_var` returning `0` for the integer 0 is falsy: compare with `=== false`.

## Collecting errors

A good form reports all problems at once. Build an `$errors` array indexed by field name; if it is empty the data is valid. Keep the cleaned values in a separate `$old` array so the form can show what the user typed (a **sticky form**).

## Multi-byte text

Names contain accented and non-Latin characters. `strlen` counts bytes, `mb_strlen` counts characters; use the `mb_` functions for length checks on user text.

#### Example: Validating a registration form

```php
<?php
declare(strict_types=1);

/**
 * @param array<string,mixed> $in
 * @return array{values: array<string,mixed>, errors: array<string,string>}
 */
function validate_registration(array $in): array
{
    $errors = [];
    $name = trim((string) ($in['name'] ?? ''));
    $email = trim((string) ($in['email'] ?? ''));
    $age = filter_var($in['age'] ?? '', FILTER_VALIDATE_INT, ['options' => ['min_range' => 18, 'max_range' => 120]]);
    $plan = (string) ($in['plan'] ?? '');

    if ($name === '' || mb_strlen($name) > 50) {
        $errors['name'] = 'Name is required and must be at most 50 characters.';
    }
    if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
        $errors['email'] = 'Enter a valid e-mail address.';
    }
    if ($age === false) {
        $errors['age'] = 'Age must be a whole number from 18 to 120.';
    }
    if (!in_array($plan, ['free', 'pro', 'team'], true)) {
        $errors['plan'] = 'Choose one of the listed plans.';
    }
    return ['values' => ['name' => $name, 'email' => $email, 'age' => $age, 'plan' => $plan], 'errors' => $errors];
}

$good = validate_registration(['name' => ' Ananya ', 'email' => 'ananya@example.com', 'age' => '29', 'plan' => 'pro']);
echo 'valid: ', json_encode($good['values']), "\n";

$bad = validate_registration(['name' => '', 'email' => 'not-an-email', 'age' => '17', 'plan' => 'gold']);
foreach ($bad['errors'] as $field => $message) {
    echo "$field: $message\n";
}
```

Expected output:

```text
valid: {"name":"Ananya","email":"ananya@example.com","age":29,"plan":"pro"}
name: Name is required and must be at most 50 characters.
email: Enter a valid e-mail address.
age: Age must be a whole number from 18 to 120.
plan: Choose one of the listed plans.
```

Every field has its own rule and error message; all problems are collected before reporting. `filter_var` with `min_range` and `max_range` both validates and converts the age to an `int`; `in_array(..., true)` is the allow list for the plan.

#### Example: Multi-byte length and sanitising helpers

```php
<?php
declare(strict_types=1);

$name = 'Zoë Åström';
echo 'strlen: ', strlen($name), ', mb_strlen: ', mb_strlen($name), "\n";

function digits_only(string $s): string
{
    return preg_replace('/\D+/', '', $s) ?? '';
}

echo digits_only('+91 (98765) 43-210'), "\n";
var_dump(filter_var('0', FILTER_VALIDATE_INT));
var_dump(filter_var('12abc', FILTER_VALIDATE_INT));
var_dump(filter_var('yes', FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE));
var_dump(filter_var('maybe', FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE));
```

Expected output:

```text
strlen: 13, mb_strlen: 10
919876543210
int(0)
bool(false)
bool(true)
NULL
```

`strlen` counts bytes (the accented letters use two), `mb_strlen` counts characters. A valid `0` is returned as `int(0)`, which is falsy, so always compare with `=== false`. With `FILTER_NULL_ON_FAILURE` an invalid boolean string gives `NULL`, not `false`.

#### Example: Sticky values and an error summary

```php
<?php
declare(strict_types=1);

function field(string $name, array $old, array $errors): string
{
    $value = $old[$name] ?? '';
    $html = '<input name="' . $name . '" value="' . htmlspecialchars((string) $value, ENT_QUOTES, 'UTF-8') . '">';
    if (isset($errors[$name])) {
        $html .= ' <span class="error">' . htmlspecialchars($errors[$name], ENT_QUOTES, 'UTF-8') . '</span>';
    }
    return $html;
}

$old = ['email' => 'bad"address'];
$errors = ['email' => 'Enter a valid e-mail address.'];
echo field('email', $old, $errors), "\n";
echo field('name', $old, $errors), "\n";
```

Expected output:

```text
<input name="email" value="bad&quot;address"> <span class="error">Enter a valid e-mail address.</span>
<input name="name" value="">
```

The user's earlier input is placed back into the field after being escaped; the quote in `bad"address` becomes `&quot;` so it cannot break out of the attribute. Escaping is covered in depth in the next lesson.

## Common mistakes

- Validating only in JavaScript or with `required` attributes.
- Treating `filter_var(...)` results as booleans and rejecting a valid `0`.
- Using `strlen` for the length of names and messages.
- Stopping at the first error instead of reporting all of them.
- Using a deny list (`!= 'admin'`) where an allow list is possible.
