<?php
declare(strict_types=1);

echo "Welcome to PHP-101!\n";
printf("PHP major.minor: %d.%d\n", PHP_MAJOR_VERSION, PHP_MINOR_VERSION);
echo "Operating family: " . PHP_OS_FAMILY . "\n";
echo "Running via CLI SAPI? " . (PHP_SAPI === 'cli' ? 'yes' : 'no') . "\n";
