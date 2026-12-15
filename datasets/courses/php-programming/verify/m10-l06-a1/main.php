<?php
declare(strict_types=1);

class Student
{
    private const A = 85;
    private const B = 70;
    private const C = 50;

    /** @var int[] */
    private array $marks = [];

    public function __construct(
        public readonly string $roll,
        public readonly string $name,
    ) {
    }

    public function addMark(int $mark): void
    {
        if ($mark < 0 || $mark > 100) {
            throw new InvalidArgumentException("Mark $mark is outside 0..100");
        }
        $this->marks[] = $mark;
    }

    public function average(): float
    {
        return $this->marks === [] ? 0.0 : array_sum($this->marks) / count($this->marks);
    }

    public function letter(): string
    {
        $avg = $this->average();
        return match (true) {
            $avg >= self::A => 'A',
            $avg >= self::B => 'B',
            $avg >= self::C => 'C',
            default => 'F',
        };
    }
}

class GradeBook
{
    /** @var array<string, Student> */
    private array $students = [];

    public function __construct(public readonly string $course)
    {
    }

    public function enrol(Student $s): void
    {
        if (isset($this->students[$s->roll])) {
            throw new InvalidArgumentException("Roll number {$s->roll} is already enrolled");
        }
        $this->students[$s->roll] = $s;
    }

    public function mark(string $roll, int $mark): void
    {
        if (!isset($this->students[$roll])) {
            throw new InvalidArgumentException("Unknown roll number $roll");
        }
        $this->students[$roll]->addMark($mark);
    }

    public function top(): ?Student
    {
        $best = null;
        foreach ($this->students as $s) {
            if ($best === null || $s->average() > $best->average()) {
                $best = $s;
            }
        }
        return $best;
    }

    public function report(): string
    {
        $sorted = $this->students;
        ksort($sorted);
        $lines = ["Report for {$this->course}"];
        $sum = 0.0;
        foreach ($sorted as $s) {
            $lines[] = sprintf('%-4s %-8s %5.1f  %s', $s->roll, $s->name, $s->average(), $s->letter());
            $sum += $s->average();
        }
        $classAvg = $sorted === [] ? 0.0 : $sum / count($sorted);
        $lines[] = sprintf('Class average: %.1f', $classAvg);
        return implode("\n", $lines) . "\n";
    }
}

$book = new GradeBook('PHP-101');
$book->enrol(new Student('R03', 'Chen'));
$book->enrol(new Student('R01', 'Amara'));
$book->enrol(new Student('R02', 'Bilal'));

foreach ([['R01', 92], ['R01', 81], ['R02', 64], ['R02', 70], ['R03', 45], ['R03', 58]] as [$roll, $mark]) {
    $book->mark($roll, $mark);
}

$attempts = [
    fn () => $book->mark('R02', 105),
    fn () => $book->mark('R09', 50),
    fn () => $book->enrol(new Student('R01', 'Someone')),
];
foreach ($attempts as $attempt) {
    try {
        $attempt();
    } catch (InvalidArgumentException $e) {
        echo 'Error: ', $e->getMessage(), "\n";
    }
}

echo $book->report();
$top = $book->top();
echo 'Top student: ', $top?->name ?? 'none', "\n";
