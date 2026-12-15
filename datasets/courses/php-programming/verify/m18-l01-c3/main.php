<?php
declare(strict_types=1);

function check_upload(string $originalName, string $content, int $maxBytes = 1_000_000): array
{
    $problems = [];
    if (strlen($content) === 0 || strlen($content) > $maxBytes) {
        $problems[] = 'size out of range';
    }
    $finfo = new finfo(FILEINFO_MIME_TYPE);
    $mime = $finfo->buffer($content);
    $allowed = ['image/png' => 'png', 'image/jpeg' => 'jpg', 'text/plain' => 'txt'];
    if (!isset($allowed[$mime])) {
        $problems[] = "type $mime not allowed";
    }
    $ext = strtolower(pathinfo($originalName, PATHINFO_EXTENSION));
    if (isset($allowed[$mime]) && $ext !== $allowed[$mime] && !($mime === 'image/jpeg' && $ext === 'jpeg')) {
        $problems[] = "extension .$ext does not match content";
    }
    $stored = $problems === [] ? bin2hex(random_bytes(8)) . '.' . $allowed[$mime] : null;   // our own name, never the client's
    return ['ok' => $problems === [], 'problems' => $problems, 'stored_as_ext' => $stored === null ? null : pathinfo($stored, PATHINFO_EXTENSION)];
}

$png = base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==');
echo json_encode(check_upload('photo.png', $png)), "\n";
echo json_encode(check_upload('shell.php', "<?php system(\$_GET['c']);")), "\n";
echo json_encode(check_upload('evil.png', "<?php echo 'hi';")), "\n";
echo json_encode(check_upload('notes.txt', 'plain notes')), "\n";
echo json_encode(check_upload('empty.txt', '')), "\n";
