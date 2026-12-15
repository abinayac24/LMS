<?php
declare(strict_types=1);

class Rectangle
{
    public function __construct(
        public readonly float $width,
        public readonly float $height,
    ) {
        if ($width <= 0 || $height <= 0) {
            throw new InvalidArgumentException('Sides must be greater than zero');
        }
    }

    public function area(): float
    {
        return $this->width * $this->height;
    }

    public function perimeter(): float
    {
        return 2 * ($this->width + $this->height);
    }

    public function isSquare(): bool
    {
        return $this->width === $this->height;
    }
}

foreach ([new Rectangle(4, 2.5), new Rectangle(3, 3)] as $r) {
    printf("%gx%g: area %.2f, perimeter %.2f, square: %s\n",
        $r->width, $r->height, $r->area(), $r->perimeter(), $r->isSquare() ? 'yes' : 'no');
}

try {
    new Rectangle(0, 5);
} catch (InvalidArgumentException $e) {
    echo 'Rejected: ', $e->getMessage(), "\n";
}
