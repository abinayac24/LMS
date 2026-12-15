<?php
declare(strict_types=1);

var_dump("5" + 3);
var_dump("2.5" * 2);
var_dump(10 / 4);
var_dump(10 / 5);
var_dump(intdiv(10, 4));
var_dump("10" . 5);
var_dump((int) "42abc");
var_dump((int) 9.99);
var_dump((bool) "0");
var_dump((bool) "0.0");
var_dump((bool) []);
var_dump((string) false);
var_dump(0.1 + 0.2 == 0.3);
var_dump(abs((0.1 + 0.2) - 0.3) < 0.000001);
