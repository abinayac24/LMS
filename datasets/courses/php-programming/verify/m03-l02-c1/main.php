<?php
declare(strict_types=1);

$day = "Sat";
switch ($day) {
    case "Sat":
    case "Sun":
        $type = "weekend";
        break;
    case "Fri":
        $type = "almost weekend";
        break;
    default:
        $type = "weekday";
}
echo "$day is a $type\n";

$level = 2;
echo "Membership level $level includes:\n";
switch ($level) {
    case 1:
        echo "- Bronze perks\n";
        // no break: higher levels also get lower perks
    case 2:
        echo "- Silver perks\n";
        // no break
    case 3:
        echo "- Gold perks\n";
}

$input = "1";
switch ($input) {
    case 1:
        echo "switch matched the string \"1\" with the int 1\n";
        break;
}
