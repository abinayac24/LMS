<?php
declare(strict_types=1);

namespace Shop\Models {
    class User
    {
        public function __construct(public string $name) {}
    }
    const VERSION = '1.0';
    function helper(): string { return __FUNCTION__; }
}

namespace Library\Auth {
    class User
    {
        public function __construct(public string $login) {}
    }
}

namespace App {
    use Shop\Models\User;
    use Library\Auth\User as AuthUser;
    use function Shop\Models\helper;
    use const Shop\Models\VERSION;

    $a = new User('Asha');
    $b = new AuthUser('asha01');
    echo get_class($a), "\n";
    echo $b::class, "\n";
    echo User::class, ' ', \strlen('abc'), ' ', helper(), ' ', VERSION, "\n";
    echo \DateTimeImmutable::class, "\n";
    echo namespace\Report::class, "\n";
}
