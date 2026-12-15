## Learning objectives

- Build a complete, testable form handler with validation, sticky values and escaped output.
- Keep request handling separate from rendering so every part can be verified from the command line.
- Demonstrate the handler with valid, invalid and hostile input, and explain what each case proves.

## Context

This assignment brings together everything in the module: reading request data, validating every field on the server, reporting all errors at once, keeping what the user typed, and escaping every value that is written into HTML. Work through it in the order of the requirements and run your script after each function.

## Assignment: Event registration handler

A community centre needs an event registration form. Write the PHP logic as functions so it can be tested from the command line: validate the submission, return the cleaned values and the errors, and render a confirmation or the form again with the errors.

### Requirements

1. Fields: `name` (1-50 characters), `email` (valid), `tickets` (integer 1-5), `session` (one of `morning`, `afternoon`, `evening`) and optional `newsletter` checkbox.
2. `validate_registration(array $post): array{values, errors}` collects all errors.
3. `render(array $values, array $errors): string` returns the HTML form with sticky, escaped values and an error list.
4. `confirmation(array $values): string` returns an escaped one-line summary.
5. Demonstrate three submissions: valid, invalid, and a hostile name containing HTML.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Validation rules complete and correct | 30 |
| All errors reported together | 15 |
| Sticky and escaped output | 25 |
| Functions are testable (no superglobals inside) | 15 |
| Code clarity and strict types | 15 |

### Hints

- Use `filter_var` with `FILTER_VALIDATE_INT` and options for the ticket count.
- Escape values only when they are written into HTML.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Registration handler reference solution

```php
<?php
declare(strict_types=1);

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function validate_registration(array $post): array
{
    $errors = [];
    $name = trim((string) ($post['name'] ?? ''));
    $email = trim((string) ($post['email'] ?? ''));
    $tickets = filter_var($post['tickets'] ?? '', FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 5]]);
    $session = (string) ($post['session'] ?? '');
    $newsletter = isset($post['newsletter']);

    if ($name === '' || mb_strlen($name) > 50) { $errors['name'] = 'Name is required (max 50 characters).'; }
    if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) { $errors['email'] = 'A valid e-mail is required.'; }
    if ($tickets === false) { $errors['tickets'] = 'Tickets must be a number from 1 to 5.'; }
    if (!in_array($session, ['morning', 'afternoon', 'evening'], true)) { $errors['session'] = 'Pick a session.'; }

    return ['values' => compact('name', 'email', 'tickets', 'session', 'newsletter'), 'errors' => $errors];
}

function render(array $values, array $errors): string
{
    $html = "<form method=\"post\">\n";
    foreach ($errors as $field => $message) {
        $html .= '  <p class="error">' . e($message) . "</p>\n";
    }
    $html .= '  <input name="name" value="' . e((string) $values['name']) . "\">\n";
    $html .= '  <input name="email" value="' . e((string) $values['email']) . "\">\n";
    return $html . "</form>\n";
}

function confirmation(array $v): string
{
    return sprintf('%s booked %d ticket(s) for the %s session.', e($v['name']), $v['tickets'], e($v['session']));
}

$ok = validate_registration(['name' => 'Meera', 'email' => 'meera@example.com', 'tickets' => '2', 'session' => 'evening']);
echo $ok['errors'] === [] ? confirmation($ok['values']) : render($ok['values'], $ok['errors']), "\n";

$bad = validate_registration(['name' => '', 'email' => 'nope', 'tickets' => '9', 'session' => 'night']);
echo render($bad['values'], $bad['errors']);

$evil = validate_registration(['name' => '<script>x()</script>', 'email' => 'e@example.com', 'tickets' => '1', 'session' => 'morning']);
echo confirmation($evil['values']), "\n";
```

Expected output:

```text
Meera booked 2 ticket(s) for the evening session.
<form method="post">
  <p class="error">Name is required (max 50 characters).</p>
  <p class="error">A valid e-mail is required.</p>
  <p class="error">Tickets must be a number from 1 to 5.</p>
  <p class="error">Pick a session.</p>
  <input name="name" value="">
  <input name="email" value="nope">
</form>
&lt;script&gt;x()&lt;/script&gt; booked 1 ticket(s) for the morning session.
```

The first call is valid, so the confirmation is shown. The second fails every rule and the form is rendered again with four error messages. The third shows that a hostile name is escaped in the confirmation.
