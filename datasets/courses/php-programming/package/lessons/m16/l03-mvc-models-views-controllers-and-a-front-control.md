## Learning objectives

By the end of this lesson you will be able to:

- explain the responsibilities of the model, the view and the controller,
- structure a PHP project with a public folder, source folder and templates,
- build a small router-controller-view flow with escaping in the view,
- explain dependency injection and why controllers receive their dependencies,
- recognise when logic is in the wrong layer.

## Why separate responsibilities

A page that mixes SQL queries, business rules and HTML in one file is hard to test, hard to reuse and easy to break. The **Model-View-Controller** pattern splits the application into three roles so each can change independently:

- The **model** contains the data and the business rules: entities, validation, repositories that talk to the database. It knows nothing about HTTP or HTML.
- The **view** turns data into output: an HTML template, or JSON for an API. It contains presentation logic only (loops, conditionals, escaping), never queries.
- The **controller** is the glue: it receives the request, asks the model for data or tells it to change, and chooses the view and the response (including redirects and status codes). Controllers stay thin.

## A typical project layout

```
project/
├── composer.json
├── public/            only this folder is web-accessible
│   └── index.php      the front controller
├── src/
│   ├── Controller/
│   ├── Model/
│   └── Http/          Request, Response, Router
├── templates/         views
├── config/
├── storage/           database file, logs (not public)
├── tests/
└── vendor/
```

Keeping code outside `public/` means that a server misconfiguration cannot expose your source or configuration as plain text.

## The request flow

1. The web server sends every request to `public/index.php`.
2. The front controller loads the autoloader, builds a `Request` and calls the router.
3. The router chooses a controller method from the URL and HTTP method.
4. The controller uses model classes (for example `BookRepository`) to read or write data.
5. The controller renders a template with the data, or builds a JSON response.
6. The response (status, headers, body) is sent to the client.

## Views and escaping

Templates are the place where cross-site scripting happens. A helper such as `e()` that calls `htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')` should be used for every dynamic value. Template engines such as Twig and Blade escape by default, which is the main reason to use them in larger projects.

## Dependency injection

A controller should not create its own database connection or repository with `new` inside methods. Instead, the objects it needs are passed to its constructor (**dependency injection**). The front controller, or a small container, builds the objects once and wires them together. This makes it possible to test a controller with an in-memory repository and to swap the implementation without editing the controller. Depend on an interface (`BookRepository`) rather than a concrete class when there is more than one implementation.

## When to use a framework

The example in this lesson is deliberately small so you see every moving part. In production projects, Symfony, Laravel or Slim provide routing, dependency injection, templates, validation, security and testing support, and are better maintained than a home-grown framework. The concepts you learn here are exactly what these frameworks implement.

## Signs of a design problem

SQL in a template, HTML in a model, `$_POST` read inside a model, a controller with hundreds of lines, or business rules (discount calculation) inside a controller are all signs that code sits in the wrong layer.

#### Example: A small MVC application with injected dependencies

```php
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
```

Expected output:

```text
/books -> 200
<ul>
  <li><a href="/books/1">Learning PHP</a> by A. Rao</li>
  <li><a href="/books/2">Tom &amp; Jerry &lt;Guide&gt;</a> by S. Mehta</li>
</ul>

/books/2 -> 200
<h1>Tom &amp; Jerry &lt;Guide&gt;</h1><p>S. Mehta</p>

/books/9 -> 404
<h1>Not found</h1>

/nowhere -> 404
<h1>Not found</h1>
```

The controller receives a repository and a view through its constructor and returns a status and body. The title `Tom & Jerry <Guide>` is escaped by the view (`&amp;`, `&lt;`), so a user-controlled title cannot inject markup.

## Common mistakes

- Putting business rules in controllers or templates.
- Creating dependencies with `new` inside controller methods, which makes testing hard.
- Echoing user data in templates without escaping.
- Exposing the project root instead of `public/` as the web root.
- Building a large home-grown framework instead of using a maintained one.
