## Learning objectives

- Check your understanding of namespaces, Composer, autoloading and the MVC pattern.
- Explain why each convention exists.

## Questions

**Q1.** *(Multiple choice (one answer))* With the mapping `"App\\": "src/"`, where does PSR-4 expect the class `App\Http\HomeController`?

- A. app/http/homecontroller.php
- B. src/Http/HomeController.php
- C. src/App/Http/HomeController.php
- D. vendor/App/Http/HomeController.php

**Q2.** *(True or false)* You should commit the `vendor/` directory but not `composer.lock`.

- True
- False

**Q3.** *(Multiple choice (one answer))* Which command installs exactly the versions recorded in `composer.lock`?

- A. composer install
- B. composer update
- C. composer init
- D. composer dump-autoload

**Q4.** *(Fill in the blank)* In a namespaced file, the global class `DateTimeImmutable` must be imported with `use` or written as ___DateTimeImmutable.

**Q5.** *(Short answer)* What does the caret in the constraint `^3.5` allow?

**Q6.** *(Multiple choice (several answers))* Which tasks belong in the controller of an MVC application?

- A. Read request parameters and choose the response
- B. Write SQL queries
- C. Call the model and pick a view
- D. Format HTML markup

**Q7.** *(Find the bug)* The autoloader works on Windows but fails on Linux for `App\Models\User` stored in `src/models/User.php`. What is wrong?

**Q8.** *(True or false)* Dependency injection means a class receives the objects it needs instead of creating them itself.

- True
- False

**Q9.** *(Short answer)* Why should only the `public/` directory be the web server's document root?

---

## Answer key

Try every question before reading this part.

**Q1.** B (src/Http/HomeController.php)  
The prefix `App\` is replaced by `src/`, the remaining path is `Http/HomeController.php`.

**Q2.** False  
Commit `composer.lock` (reproducible installs) and ignore `vendor/`, which can be recreated.

**Q3.** A (composer install)  
`composer install` honours the lock file; `composer update` changes it.

**Q4.** \  
A leading backslash means fully qualified, so PHP does not look in the current namespace.

**Q5.** Versions from 3.5.0 up to but not including 4.0.0.  
Composer follows semantic versioning: new minor and patch versions are accepted, a new major version is not.

**Q6.** A (Read request parameters and choose the response), C (Call the model and pick a view)  
The controller reads the request, calls the model and chooses the response. SQL belongs to the model/repository, HTML to the view.

**Q7.** The folder name is `models` but the namespace is `Models`; Linux paths are case-sensitive.  
Rename the directory so path and namespace match exactly.

**Q8.** True  
This makes classes easier to test and to change.

**Q9.** So configuration, source code and storage files cannot be requested directly from the web.  
Even a misconfigured PHP handler then cannot expose secrets.
