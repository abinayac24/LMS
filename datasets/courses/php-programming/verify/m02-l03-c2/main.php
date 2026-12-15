<?php
declare(strict_types=1);

var_dump(5 == "5");
var_dump(5 === "5");
var_dump(5 != "5");
var_dump(5 !== "5");
var_dump(0 == "a");
var_dump("1" == "01");
var_dump("abc" == "ABC");
var_dump(null == false);
var_dump(null === false);
var_dump(1 <=> 2);
var_dump("b" <=> "a");
var_dump([1, 2] <=> [1, 2]);
