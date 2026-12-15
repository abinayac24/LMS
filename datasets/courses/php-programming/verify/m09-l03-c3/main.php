<?php
declare(strict_types=1);

final class User implements JsonSerializable
{
    public function __construct(
        private int $id,
        private string $name,
        private string $passwordHash,
        private DateTimeImmutable $createdAt,
    ) {}

    public function jsonSerialize(): array
    {
        return [
            'id' => $this->id,
            'name' => $this->name,
            'createdAt' => $this->createdAt->format('Y-m-d'),
        ];   // the password hash is deliberately left out
    }
}

$users = [new User(1, 'Asha', '$2y$10$hash', new DateTimeImmutable('2026-03-05')), new User(2, 'Ravi', '$2y$10$other', new DateTimeImmutable('2026-04-17'))];
echo json_encode(['users' => $users], JSON_PRETTY_PRINT), "\n";
