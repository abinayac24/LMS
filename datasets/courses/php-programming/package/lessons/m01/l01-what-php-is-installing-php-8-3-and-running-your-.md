## Learning objectives

By the end of this lesson you will be able to:

- explain what PHP does on a server and when PHP 8 is chosen for backend and full-stack web projects,
- install PHP 8.3+ on Windows, macOS, or Linux (standalone CLI or via XAMPP/Laragon) and verify `php -v`,
- create and execute PHP scripts from both the command line (`php main.php`) and PHP's built-in development server (`php -S localhost:8000`).

## Why PHP powers so much of the web

PHP ("PHP: Hypertext Preprocessor") is a server-side scripting language designed specifically for web backends, dynamic HTML rendering, JSON APIs, and CLI automation. Modern PHP 8.x differs dramatically from older PHP 5 scripts: it offers JIT compilation, strict scalar/return type declarations, union types, attributes, enums, `match` expressions, and Composer package management.

When a browser requests `/profile.php`, the web server invokes PHP to execute the `.php` file, talk to a database or session store, and emit HTML or JSON bytes back over HTTP. The visitor never downloads your `.php` source code.

## Installing PHP 8.3 and Composer

- **Windows**: Download the official VS16 x64 Thread-Safe ZIP from Windows PHP Downloads, unzip to `C:\php`, enable `php_openssl` and `php_pdo_sqlite` in `php.ini`, and add `C:\php` to `PATH`. Alternatively install **Laragon** or **XAMPP** for bundled Apache + MySQL + phpMyAdmin.
- **macOS**: Run `brew install php composer` with Homebrew, then verify `php -v`.
- **Linux (Ubuntu/Debian)**: Run `sudo apt update && sudo apt install php-cli php-sqlite3 php-mysql php-mbstring composer`.

For learning and automated verification, run scripts directly with **`php hello.php`**. For browser testing later in the course, launch PHP's built-in server inside your project folder: **`php -S localhost:8000`**.

## Real-world application and common mistakes

Backend APIs, WordPress plugins, Laravel microservices, and CLI workers start cleanly from reproducible CLI + Composer environments (`composer.json`). Always check `php -v` and `php -m` first when debugging missing extensions.

Common mistakes:
- Double-clicking a `.php` file in a file manager expecting a browser to execute it directly without running `php` or a local server.
- Forgetting to open a fresh terminal after adding PHP to `PATH` on Windows.
- Confusing `php -S localhost:8000` (local development only) with production web servers like Nginx + PHP-FPM or Apache.

#### Example: Hello PHP 8 and runtime banner

```php
<?php
declare(strict_types=1);

echo "Welcome to PHP-101!\n";
printf("PHP major.minor: %d.%d\n", PHP_MAJOR_VERSION, PHP_MINOR_VERSION);
echo "Operating family: " . PHP_OS_FAMILY . "\n";
echo "Running via CLI SAPI? " . (PHP_SAPI === 'cli' ? 'yes' : 'no') . "\n";
```

Expected output:

```text
Welcome to PHP-101!
PHP major.minor: 8.3
Operating family: Linux
Running via CLI SAPI? yes
```

- `declare(strict_types=1);` activates strict type checks at function boundaries (covered in Module 4).
- `PHP_MAJOR_VERSION`, `PHP_MINOR_VERSION`, `PHP_OS_FAMILY`, and `PHP_SAPI` are built-in constants identifying your runtime.
