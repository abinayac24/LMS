<?php
declare(strict_types=1);

namespace App\Model {
    final class Book
    {
        public function __construct(public readonly int $id, public readonly string $title, public readonly string $author) {}
    }

    interface BookRepository
    {
        /** @return list<Book> */
        public function all(): array;
        public function find(int $id): ?Book;
    }

    final class InMemoryBookRepository implements BookRepository
    {
        /** @var array<int, Book> */
        private array $books;

        public function __construct()
        {
            $this->books = [
                1 => new Book(1, 'Learning PHP', 'A. Rao'),
                2 => new Book(2, 'Tom & Jerry <Guide>', 'S. Mehta'),
            ];
        }

        public function all(): array { return array_values($this->books); }
        public function find(int $id): ?Book { return $this->books[$id] ?? null; }
    }
}

namespace App\View {
    function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

    final class View
    {
        public function render(string $template, array $data): string
        {
            return match ($template) {
                'list' => "<ul>\n" . implode("\n", array_map(fn ($b) => '  <li><a href="/books/' . $b->id . '">' . e($b->title) . '</a> by ' . e($b->author) . '</li>', $data['books'])) . "\n</ul>",
                'show' => '<h1>' . e($data['book']->title) . '</h1><p>' . e($data['book']->author) . '</p>',
                'not_found' => '<h1>Not found</h1>',
            };
        }
    }
}

namespace App\Controller {
    use App\Model\BookRepository;
    use App\View\View;

    final class BookController
    {
        public function __construct(private BookRepository $books, private View $view) {}

        /** @return array{int, string} */
        public function index(): array
        {
            return [200, $this->view->render('list', ['books' => $this->books->all()])];
        }

        public function show(int $id): array
        {
            $book = $this->books->find($id);
            return $book === null
                ? [404, $this->view->render('not_found', [])]
                : [200, $this->view->render('show', ['book' => $book])];
        }
    }
}

namespace {
    use App\Controller\BookController;
    use App\Model\InMemoryBookRepository;
    use App\View\View;

    $controller = new BookController(new InMemoryBookRepository(), new View());

    function route(BookController $c, string $path): array
    {
        if ($path === '/books') { return $c->index(); }
        if (preg_match('#^/books/(\d+)$#', $path, $m) === 1) { return $c->show((int) $m[1]); }
        return [404, '<h1>Not found</h1>'];
    }

    foreach (['/books', '/books/2', '/books/9', '/nowhere'] as $path) {
        [$status, $html] = route($controller, $path);
        echo "$path -> $status\n$html\n\n";
    }
}
