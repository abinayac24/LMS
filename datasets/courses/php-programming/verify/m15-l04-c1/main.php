<?php
declare(strict_types=1);

function reason_phrase(int $status): string
{
    return match ($status) {
        200 => 'OK', 201 => 'Created', 204 => 'No Content',
        400 => 'Bad Request', 401 => 'Unauthorized', 403 => 'Forbidden', 404 => 'Not Found',
        409 => 'Conflict', 422 => 'Unprocessable Content', 429 => 'Too Many Requests',
        500 => 'Internal Server Error',
        default => throw new InvalidArgumentException("Unsupported status $status"),
    };
}

function json_response(int $status, array $data): string
{
    return "HTTP/1.1 $status " . reason_phrase($status) . "\nContent-Type: application/json\n\n" . json_encode($data, JSON_THROW_ON_ERROR);
}

echo json_response(201, ['id' => 5]), "\n";
echo json_response(404, ['error' => 'Not found']), "\n";
try {
    reason_phrase(418);
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
