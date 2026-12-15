<?php
declare(strict_types=1);

const ROLE_PERMISSIONS = [
    'viewer' => ['post.read'],
    'author' => ['post.read', 'post.create', 'post.update.own'],
    'editor' => ['post.read', 'post.create', 'post.update.own', 'post.update.any', 'post.delete'],
];

function can(array $user, string $permission, ?array $post = null): bool
{
    $granted = ROLE_PERMISSIONS[$user['role']] ?? [];

    if ($permission === 'post.update') {
        if (in_array('post.update.any', $granted, true)) {
            return true;
        }
        return $post !== null
            && in_array('post.update.own', $granted, true)
            && $post['author_id'] === $user['id'];
    }
    return in_array($permission, $granted, true);
}

$users = [
    ['id' => 1, 'name' => 'Vic', 'role' => 'viewer'],
    ['id' => 2, 'name' => 'Ana', 'role' => 'author'],
    ['id' => 3, 'name' => 'Eli', 'role' => 'editor'],
    ['id' => 4, 'name' => 'Gus', 'role' => 'guest'],
];
$anasPost = ['id' => 10, 'author_id' => 2];
$elisPost = ['id' => 11, 'author_id' => 3];

foreach ($users as $user) {
    $answers = [];
    foreach (['post.read', 'post.create', 'post.delete'] as $permission) {
        $answers[] = $permission . '=' . (can($user, $permission) ? 'yes' : 'no');
    }
    $answers[] = 'edit#10=' . (can($user, 'post.update', $anasPost) ? 'yes' : 'no');
    $answers[] = 'edit#11=' . (can($user, 'post.update', $elisPost) ? 'yes' : 'no');
    printf("%-4s %-7s %s\n", $user['name'], $user['role'], implode(' ', $answers));
}
