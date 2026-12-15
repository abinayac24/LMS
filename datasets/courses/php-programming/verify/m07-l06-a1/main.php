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
