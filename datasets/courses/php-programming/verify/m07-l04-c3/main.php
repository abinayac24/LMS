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
