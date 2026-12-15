<?php
declare(strict_types=1);

for ($i = 10; $i > 0; $i -= 3) {
    echo $i, " ";
}
echo "\n";

for ($i = 1; $i <= 4; $i++) {
    for ($j = 1; $j <= 4; $j++) {
        printf("%4d", $i * $j);
    }
    echo "\n";
}

for ($row = 1; $row <= 4; $row++) {
    echo str_repeat("*", $row), "\n";
}
