## Learning objectives

- Demonstrate understanding of the whole course: language fundamentals, functions and data structures, forms and sessions, files and JSON, object-oriented programming, exceptions, databases, security, REST APIs, Composer and MVC.
- Use the answer key and explanations to identify the topics you should review again.

## Instructions

This **final assessment** has twenty questions. Work through it without looking at the lessons first, then compare your answers with the answer key and read every explanation, including those of the questions you answered correctly. A score of 80 percent or more shows that you are ready for professional PHP work with the topics covered in this course.

## Questions

**Q1.** *(Multiple choice (one answer))* What does `declare(strict_types=1);` change?

- A. It enables strict error reporting
- B. Scalar type declarations are enforced without coercion
- C. It disables type juggling for all files
- D. It makes variables immutable

**Q2.** *(Predict the output)* What does this print?

```php
<?php
$a = [1 => 'a', 2 => 'b', 1 => 'c', 'x' => 'd'];
echo count($a);
```

**Q3.** *(Multiple choice (one answer))* Which function should be used to output untrusted text inside an HTML element?

- A. strip_tags
- B. addslashes
- C. htmlspecialchars
- D. urlencode

**Q4.** *(True or false)* `==` and `===` always give the same result for values of the same type.

- True
- False

**Q5.** *(Multiple choice (one answer))* What is the correct way to store a user password?

- A. md5($password)
- B. sha1($password . $salt)
- C. base64_encode($password)
- D. password_hash($password, PASSWORD_DEFAULT)

**Q6.** *(Fill in the blank)* To prevent session fixation, call ___(true) right after a successful login.

**Q7.** *(Multiple choice (one answer))* A PDO query uses `WHERE email = :email` with `execute([':email' => $input])`. What does this prevent?

- A. SQL injection through that value
- B. Cross-site scripting
- C. CSRF
- D. Brute-force logins

**Q8.** *(Short answer)* Why are the update of a ticket and its history row written in one transaction?

**Q9.** *(Multiple choice (one answer))* Which HTTP status is best for a request with valid JSON that fails validation rules?

- A. 200
- B. 401
- C. 422
- D. 500

**Q10.** *(True or false)* A request for a record that belongs to another user should return 403 so the user knows it exists.

- True
- False

**Q11.** *(Multiple choice (several answers))* Which of these are idempotent HTTP methods?

- A. GET
- B. PUT
- C. DELETE
- D. POST

**Q12.** *(Predict the output)* What does this print?

```php
<?php
class P { function hi(): string { return 'Hi P.'; } }
class C extends P { function hi(): string { return 'Hi A.'; } }
echo (new C)->hi();
```

**Q13.** *(Multiple choice (one answer))* Which feature lets two unrelated classes share a method implementation without inheritance?

- A. An interface
- B. A trait
- C. An abstract class
- D. A closure

**Q14.** *(Short answer)* What is the difference between `catch (Exception $e)` and `catch (Throwable $e)`?

**Q15.** *(Multiple choice (one answer))* With PSR-4 and the mapping `"App\\": "src/"`, where is the class `App\Http\Router`?

- A. App/Http/Router.php
- B. src/App/Http/Router.php
- C. src/Http/Router.php
- D. vendor/App/Router.php

**Q16.** *(True or false)* `composer.lock` should be committed for an application.

- True
- False

**Q17.** *(Find the bug)* This code reads JSON from a request: `$data = $_POST['title'];` and the client sends `application/json`. What is wrong?

**Q18.** *(Multiple choice (one answer))* Which header makes the browser refuse to guess a different MIME type than the declared one?

- A. X-Content-Type-Options: nosniff
- B. X-Powered-By
- C. Server
- D. Accept-Ranges

**Q19.** *(Multiple choice (several answers))* Which controls protect against CSRF?

- A. Anti-CSRF token
- B. htmlspecialchars
- C. SameSite cookie attribute
- D. Prepared statements

**Q20.** *(Short answer)* Name two things that must be different between a development and a production php.ini.

---

## Answer key

Try every question before reading this part.

**Q1.** B (Scalar type declarations are enforced without coercion)  
Scalar type declarations are enforced for calls made from that file; `'5'` is not silently converted to the integer `5`.

**Q2.** 3  
`count()` returns the number of elements; the duplicate key `1` overwrote the earlier value.

**Q3.** C (htmlspecialchars)  
`htmlspecialchars` with `ENT_QUOTES` and UTF-8 encodes characters that have meaning in HTML.

**Q4.** False  
They differ for numeric strings, for example `'1e3' == '1000'` is true but `'1e3' === '1000'` is false.

**Q5.** D (password_hash($password, PASSWORD_DEFAULT))  
Use `password_hash()` and verify with `password_verify()`; never store reversible or fast hashes.

**Q6.** session_regenerate_id  
A new session id is issued and the old one is deleted.

**Q7.** A (SQL injection through that value)  
The value is sent separately from the SQL text, so it can never change the query structure (SQL injection).

**Q8.** So both succeed or both fail and the audit trail never disagrees with the data.  
Use `beginTransaction`, `commit` and `rollBack` in a `catch`.

**Q9.** C (422)  
422 signals a well-formed request whose content is not acceptable; 400 is for malformed requests.

**Q10.** False  
Return 404: it avoids revealing that the record exists.

**Q11.** A (GET), B (PUT), C (DELETE)  
GET, PUT and DELETE can be repeated with the same final state; POST normally creates a new resource each time.

**Q12.** Hi A.  
The child class overrides the parent's method and does not call `parent::hi()`, so only the child's text is printed.

**Q13.** B (A trait)  
A trait provides reusable methods that a class includes with `use`.

**Q14.** `Throwable` also catches `Error` types (such as `TypeError`); `Exception` does not.  
Both `Exception` and `Error` implement `Throwable`.

**Q15.** C (src/Http/Router.php)  
Remove the prefix, convert backslashes to slashes and add `.php`: `src/Http/Router.php`.

**Q16.** True  
It records the exact versions so that every environment installs the same code.

**Q17.** `$_POST` is only filled for form-encoded bodies; read `php://input` and use `json_decode`.  
`json_decode(file_get_contents('php://input'), true, 512, JSON_THROW_ON_ERROR)`.

**Q18.** A (X-Content-Type-Options: nosniff)  
`X-Content-Type-Options: nosniff`.

**Q19.** A (Anti-CSRF token), C (SameSite cookie attribute)  
A per-session token checked with `hash_equals` and `SameSite` cookies. `htmlspecialchars` protects against XSS and prepared statements against SQL injection.

**Q20.** Errors are displayed in development (`display_errors=On`) but only logged in production; secure session cookie flags are enabled in production.  
Also `expose_php=Off` and HTTPS-only cookies in production.
