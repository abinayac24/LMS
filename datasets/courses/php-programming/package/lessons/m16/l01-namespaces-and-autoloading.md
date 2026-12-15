## Learning objectives

By the end of this lesson you will be able to:

- explain the name collisions that namespaces prevent,
- declare namespaces and import classes, functions and constants with `use`,
- distinguish unqualified, qualified and fully qualified names,
- write an autoloader with `spl_autoload_register` that maps class names to files,
- avoid the usual mistakes with leading backslashes and global functions.

## The problem namespaces solve

As programs grow and use third-party libraries, two authors will inevitably both write a class called `User`, `Logger` or `Router`. Without a way to separate them, PHP would refuse to run because a class cannot be declared twice. A **namespace** is a prefix that groups related classes, interfaces, functions and constants, so the full name of a class becomes `App\Models\User` instead of just `User`. Your application and a payment library can both have a `User` class as long as they live in different namespaces.

## Declaring and using namespaces

A file declares its namespace with the `namespace` statement, which must be the first statement after `declare(strict_types=1);`. Everything declared below it belongs to that namespace. The convention is one class per file, and a namespace that mirrors the folder structure.

A name can be written in three ways. An **unqualified** name (`User`) is resolved relative to the current namespace. A **qualified** name (`Models\User`) is resolved relative to the current namespace too. A **fully qualified** name begins with a backslash (`\App\Models\User`) and always means exactly that class. Use `use App\Models\User;` at the top of a file to import a class so you can write `User` in the body; add `as` to rename an import when two classes have the same short name (`use Lib\Logger as LibLogger;`). Classes in the global namespace, such as `DateTimeImmutable` or `InvalidArgumentException`, must be imported or written with a leading backslash when you are inside a namespace, because an unqualified name is looked up in the current namespace first. Functions and constants fall back to the global namespace automatically, which is why `strlen()` works everywhere, but importing with `use function` and `use const` is allowed and makes the dependency explicit.

## Autoloading

Without autoloading you must write `require` for every class file, in the right order. **Autoloading** lets PHP load a class file on demand: when code uses a class that is not yet defined, PHP calls the registered autoloader functions with the class name, and the function is expected to `require` the file. You register one with `spl_autoload_register(function (string $class): void { ... })`. A typical autoloader strips a namespace prefix, converts backslashes to directory separators, appends `.php` and includes the file if it exists. Because the file is only loaded when needed, start-up is fast and unused classes cost nothing.

## Why a standard matters

Every project could invent its own mapping, but then libraries could not be combined. The community standard **PSR-4** defines the mapping from a namespace prefix to a base directory, and Composer implements it for you. The next lessons use both.

## Good practice

- One class, interface, trait or enum per file, file name equal to the class name.
- Namespace equals directory path below the source root.
- Do not call `require` for classes; rely on the autoloader.
- Keep function and constant namespaces rare; classes carry most code.

#### Example: Namespaces, use and name resolution

```php
<?php
declare(strict_types=1);

namespace Shop\Models {
    class User
    {
        public function __construct(public string $name) {}
    }
    const VERSION = '1.0';
    function helper(): string { return __FUNCTION__; }
}

namespace Library\Auth {
    class User
    {
        public function __construct(public string $login) {}
    }
}

namespace App {
    use Shop\Models\User;
    use Library\Auth\User as AuthUser;
    use function Shop\Models\helper;
    use const Shop\Models\VERSION;

    $a = new User('Asha');
    $b = new AuthUser('asha01');
    echo get_class($a), "\n";
    echo $b::class, "\n";
    echo User::class, ' ', \strlen('abc'), ' ', helper(), ' ', VERSION, "\n";
    echo \DateTimeImmutable::class, "\n";
    echo namespace\Report::class, "\n";
}
```

Expected output:

```text
Shop\Models\User
Library\Auth\User
Shop\Models\User 3 Shop\Models\helper 1.0
DateTimeImmutable
App\Report
```

Two classes named `User` coexist because their namespaces differ. `use ... as` gives the second one a different local name, `::class` returns the fully qualified name, and `namespace\Report` means 'Report in the current namespace' (the class does not need to exist for `::class`).

#### Example: A hand-written PSR-4 style autoloader

```php
<?php
declare(strict_types=1);

$root = sys_get_temp_dir() . '/php101_autoload_' . bin2hex(random_bytes(4));
mkdir("$root/src/Domain", 0777, true);

file_put_contents("$root/src/Domain/Money.php", <<<'PHP'
<?php
declare(strict_types=1);
namespace App\Domain;

final class Money
{
    public function __construct(public readonly int $cents) {}
    public function format(): string { return number_format($this->cents / 100, 2); }
}
PHP);

$loaded = [];
spl_autoload_register(function (string $class) use ($root, &$loaded): void {
    $prefix = 'App\\';
    if (!str_starts_with($class, $prefix)) {
        return;
    }
    $relative = substr($class, strlen($prefix));
    $file = $root . '/src/' . str_replace('\\', '/', $relative) . '.php';
    if (is_file($file)) {
        $loaded[] = $class;
        require $file;
    }
});

echo 'before use: ', class_exists('App\Domain\Money', false) ? 'loaded' : 'not loaded', "\n";
$m = new App\Domain\Money(123456);
echo 'after use: ', class_exists('App\Domain\Money', false) ? 'loaded' : 'not loaded', "\n";
echo $m->format(), "\n";
echo 'unknown class: ', class_exists('App\Domain\Missing') ? 'found' : 'not found', "\n";
echo 'autoloader calls: ', implode(', ', $loaded), "\n";

unlink("$root/src/Domain/Money.php");
rmdir("$root/src/Domain");
rmdir("$root/src");
rmdir($root);
```

Expected output:

```text
before use: not loaded
after use: loaded
1,234.56
unknown class: not found
autoloader calls: App\Domain\Money
```

The class file does not exist in memory until it is first used. The autoloader maps `App\Domain\Money` to `src/Domain/Money.php`. Looking up a class that has no file simply returns false and the autoloader is not forced to throw.

## Common mistakes

- Putting `namespace` after other code; it must come first (after `declare`).
- Forgetting to import global classes inside a namespace (`new DateTime()` is looked up as `App\DateTime`).
- Starting a `use` import with a leading backslash (not needed; it is always fully qualified).
- File paths that do not match the namespace, especially case on Linux servers (`user.php` is not `User.php`).
- Calling `require` for classes in addition to the autoloader.
