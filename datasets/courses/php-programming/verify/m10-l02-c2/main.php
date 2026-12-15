<?php
declare(strict_types=1);

class Draft
{
    public string $title;
}

class Article
{
    public function __construct(
        public readonly string $title,
        public readonly array $tags = [],
    ) {
        if (trim($title) === '') {
            throw new InvalidArgumentException('Title is required');
        }
    }
}

$d = new Draft();
try {
    echo $d->title;
} catch (Error $e) {
    echo get_class($e), ': ', $e->getMessage(), "\n";
}

$a = new Article('Learning PHP', ['php', 'oop']);
echo $a->title, ' [', implode(', ', $a->tags), "]\n";

try {
    new Article('   ');
} catch (InvalidArgumentException $e) {
    echo 'Rejected: ', $e->getMessage(), "\n";
}
