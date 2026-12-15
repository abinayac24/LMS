<?php
declare(strict_types=1);

ob_start();   // buffer output so the "headers already sent" rule does not interfere in this demo

final class MemoryHandler implements SessionHandlerInterface
{
    public static array $store = [];
    public function open(string $path, string $name): bool { return true; }
    public function close(): bool { return true; }
    public function read(string $id): string|false { return self::$store[$id] ?? ''; }
    public function write(string $id, string $data): bool { self::$store[$id] = $data; return true; }
    public function destroy(string $id): bool { unset(self::$store[$id]); return true; }
    public function gc(int $max): int|false { return 0; }
}

session_set_save_handler(new MemoryHandler(), true);
session_id('demo-session-id-0001');      // a browser would supply this through the cookie
session_start();
$_SESSION['user_id'] = 42;
$_SESSION['name'] = 'Asha';
session_write_close();
echo 'stored: ', MemoryHandler::$store['demo-session-id-0001'], "\n";

// a later request with the same id
session_id('demo-session-id-0001');
session_start();
echo 'welcome back, ', $_SESSION['name'], ' (user ', $_SESSION['user_id'], ")\n";
$_SESSION = [];
session_destroy();
echo 'sessions left: ', count(MemoryHandler::$store), "\n";
ob_end_flush();
