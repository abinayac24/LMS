<?php
declare(strict_types=1);

function e(string $s): string
{
    return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

$comment = '<script>alert("hacked")</script> Nice <b>post</b> & "great"';
echo '<p>' . $comment . "</p>\n";          // unsafe: the browser would run the script
echo '<p>' . e($comment) . "</p>\n";       // safe: shown as text
echo '<input value="' . e("O'Brien \" onfocus=\"evil()") . '">' . "\n";
