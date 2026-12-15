<?php
declare(strict_types=1);

set_error_handler(function (int $severity, string $message, string $file, int $line): bool {
    throw new ErrorException($message, 0, $severity, $file, $line);
});

try {
    $value = file_get_contents('/definitely/missing/file.txt');
} catch (ErrorException $e) {
    echo 'caught: ', $e->getMessage(), "\n";
}

try {
    $list = [1, 2, 3];
    echo $list[10];
} catch (ErrorException $e) {
    echo 'caught: ', $e->getMessage(), "\n";
}
restore_error_handler();
echo "handler restored\n";
