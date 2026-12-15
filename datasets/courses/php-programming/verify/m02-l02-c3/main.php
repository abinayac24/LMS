<?php
declare(strict_types=1);

const APP_NAME = "Library";
define("MAX_LOANS", 5);

echo APP_NAME, " allows ", MAX_LOANS, " loans\n";
echo "PHP major version: ", PHP_MAJOR_VERSION, "\n";
echo "Integer size: ", PHP_INT_SIZE, " bytes\n";
echo "Largest int: ", PHP_INT_MAX, "\n";
var_dump(PHP_INT_MAX + 1);
var_dump(defined("MAX_LOANS"));
var_dump(defined("MIN_LOANS"));
