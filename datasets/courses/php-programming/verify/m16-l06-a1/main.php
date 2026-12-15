<?php
declare(strict_types=1);

namespace Catalogue\Model {          // src/Model/
    final class CourseFull extends \DomainException {}   // src/Model/CourseFull.php

    final class Course                                    // src/Model/Course.php
    {
        public function __construct(public readonly int $id, public readonly string $title, private int $seats) {}
        public function seats(): int { return $this->seats; }
        public function enrol(): void
        {
            if ($this->seats === 0) { throw new CourseFull("{$this->title} is full"); }
            $this->seats--;
        }
    }

    interface CourseRepository                            // src/Model/CourseRepository.php
    {
        public function find(int $id): ?Course;
        /** @return list<Course> */
        public function all(): array;
    }

    final class InMemoryCourseRepository implements CourseRepository   // src/Model/InMemoryCourseRepository.php
    {
        private array $items;
        public function __construct() { $this->items = [1 => new Course(1, 'PHP & Web', 2), 2 => new Course(2, 'SQL <Basics>', 0)]; }
        public function find(int $id): ?Course { return $this->items[$id] ?? null; }
        public function all(): array { return array_values($this->items); }
    }
}

namespace Catalogue\View {            // src/View/View.php
    final class View
    {
        private static function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

        public function list(array $courses): string
        {
            return '<ul>' . implode('', array_map(fn ($c) => '<li>' . self::e($c->title) . ' (' . $c->seats() . ' seats)</li>', $courses)) . '</ul>';
        }
        public function show(\Catalogue\Model\Course $c): string { return '<h1>' . self::e($c->title) . '</h1>'; }
        public function message(string $m): string { return '<p>' . self::e($m) . '</p>'; }
    }
}

namespace Catalogue\Controller {      // src/Controller/CourseController.php
    use Catalogue\Model\{CourseFull, CourseRepository};
    use Catalogue\View\View;

    final class CourseController
    {
        public function __construct(private CourseRepository $courses, private View $view) {}

        public function index(): array { return [200, $this->view->list($this->courses->all())]; }

        public function show(int $id): array
        {
            $c = $this->courses->find($id);
            return $c === null ? [404, $this->view->message('Course not found')] : [200, $this->view->show($c)];
        }

        public function enrol(int $id): array
        {
            $c = $this->courses->find($id);
            if ($c === null) { return [404, $this->view->message('Course not found')]; }
            try {
                $c->enrol();
                return [200, $this->view->message("Enrolled in {$c->title}")];
            } catch (CourseFull $e) {
                return [409, $this->view->message($e->getMessage())];
            }
        }
    }
}

namespace {
    use Catalogue\Controller\CourseController;
    use Catalogue\Model\InMemoryCourseRepository;
    use Catalogue\View\View;

    $app = new CourseController(new InMemoryCourseRepository(), new View());

    function route(CourseController $c, string $method, string $path): array
    {
        if ($method === 'GET' && $path === '/courses') { return $c->index(); }
        if (preg_match('#^/courses/(\d+)(/enrol)?$#', $path, $m) === 1) {
            if ($method === 'GET' && !isset($m[2])) { return $c->show((int) $m[1]); }
            if ($method === 'POST' && isset($m[2])) { return $c->enrol((int) $m[1]); }
        }
        return [404, '<p>No such route</p>'];
    }

    foreach ([['GET', '/courses'], ['GET', '/courses/1'], ['POST', '/courses/1/enrol'], ['POST', '/courses/1/enrol'],
              ['POST', '/courses/1/enrol'], ['POST', '/courses/2/enrol'], ['GET', '/courses/9'], ['GET', '/nowhere']] as [$m, $p]) {
        [$s, $html] = route($app, $m, $p);
        echo str_pad("$m $p", 24), "$s $html\n";
    }

    echo json_encode(['name' => 'school/catalogue', 'require' => ['php' => '^8.3'], 'autoload' => ['psr-4' => ['Catalogue\\' => 'src/']]], JSON_UNESCAPED_SLASHES), "\n";
}
