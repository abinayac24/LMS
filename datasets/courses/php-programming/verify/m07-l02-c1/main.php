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
