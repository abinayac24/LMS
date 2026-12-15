<?php
declare(strict_types=1);

// Simulated request data (in a real script these arrays are filled by PHP).
$_GET  = ['q' => 'php arrays', 'page' => '2'];
$_POST = ['name' => 'Maya', 'newsletter' => 'on'];

$query = $_GET['q'] ?? '';
$page = (int) ($_GET['page'] ?? 1);
$sort = $_GET['sort'] ?? 'date';          // not sent: default is used
$wantsNewsletter = isset($_POST['newsletter']);   // checkbox: key present only when ticked
$age = $_POST['age'] ?? null;             // not sent at all

echo "query=$query page=$page sort=$sort\n";
echo 'newsletter: ' . ($wantsNewsletter ? 'yes' : 'no') . "\n";
var_dump($age);
var_dump($_GET['page']);
