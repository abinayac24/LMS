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
