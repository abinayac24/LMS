<?php
declare(strict_types=1);

function validate_signup(array $input): array
{
    $errors = [];
    $username = trim((string) ($input['username'] ?? ''));
    if (preg_match('/^[a-z0-9_]{3,20}$/', $username) !== 1) {
        $errors['username'] = 'use 3-20 lowercase letters, digits or _';
    }
    $age = filter_var($input['age'] ?? null, FILTER_VALIDATE_INT,
        ['options' => ['min_range' => 13, 'max_range' => 120]]);
    if ($age === false) {
        $errors['age'] = 'must be a whole number from 13 to 120';
    }
    if (!in_array($input['country'] ?? '', ['IN', 'GB', 'US', 'DE'], true)) {
        $errors['country'] = 'choose a country from the list';
    }
    return $errors;
}

function check_upload(array $file): string
{
    if ($file['error'] !== UPLOAD_ERR_OK) {
        return 'rejected: upload error ' . $file['error'];
    }
    if ($file['size'] > 2_000_000) {
        return 'rejected: larger than 2 MB';
    }
    $allowed = ['png' => 'image/png', 'jpg' => 'image/jpeg', 'pdf' => 'application/pdf'];
    $extension = strtolower(pathinfo($file['name'], PATHINFO_EXTENSION));
    if (!isset($allowed[$extension])) {
        return "rejected: .$extension files are not allowed";
    }
    $realType = (new finfo(FILEINFO_MIME_TYPE))->file($file['tmp_name']);
    if ($realType !== $allowed[$extension]) {
        return "rejected: content is $realType";
    }
    return "accepted as $realType";
}

$forms = [
    ['username' => 'asha_k', 'age' => '29', 'country' => 'IN'],
    ['username' => 'A<script>', 'age' => '9', 'country' => 'XX'],
    ['username' => 'bo', 'age' => '30.5'],
];
foreach ($forms as $i => $form) {
    $errors = validate_signup($form);
    echo "Form $i: " . ($errors === [] ? 'valid' : json_encode($errors)) . PHP_EOL;
}

$dir = sys_get_temp_dir() . '/upload-demo';
@mkdir($dir);
file_put_contents("$dir/a", base64_decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='));
file_put_contents("$dir/b", "<?php system(\$_GET['cmd']); ?>\n");

$uploads = [
    ['name' => 'avatar.PNG', 'type' => 'image/png', 'size' => filesize("$dir/a"), 'tmp_name' => "$dir/a", 'error' => UPLOAD_ERR_OK],
    ['name' => 'photo.png', 'type' => 'image/png', 'size' => filesize("$dir/b"), 'tmp_name' => "$dir/b", 'error' => UPLOAD_ERR_OK],
    ['name' => 'tool.exe', 'type' => 'image/png', 'size' => 1200, 'tmp_name' => "$dir/b", 'error' => UPLOAD_ERR_OK],
    ['name' => 'scan.pdf', 'type' => 'application/pdf', 'size' => 5_000_000, 'tmp_name' => "$dir/b", 'error' => UPLOAD_ERR_OK],
    ['name' => '', 'type' => '', 'size' => 0, 'tmp_name' => '', 'error' => UPLOAD_ERR_NO_FILE],
];
foreach ($uploads as $file) {
    echo str_pad($file['name'] === '' ? '(none)' : $file['name'], 12) . check_upload($file) . PHP_EOL;
}
