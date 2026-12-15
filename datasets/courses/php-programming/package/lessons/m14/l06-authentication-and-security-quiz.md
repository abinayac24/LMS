## Learning objectives

- Check your understanding of password storage, sessions, authorisation, XSS, CSRF, SQL injection and uploads.

Answer every question before opening the answer key at the end. Aim for at least 8 out of 10.

## Questions

**Q1.** *(Multiple choice (one answer))* Which call should you use to store a user's new password?

- A. md5($password)
- B. password_hash($password, PASSWORD_DEFAULT)
- C. hash('sha256', $password)
- D. base64_encode($password)

**Q2.** *(True or false)* Calling `password_hash('secret', PASSWORD_DEFAULT)` twice returns the same string both times.

- True
- False

**Q3.** *(Predict the output)* What does this print?

```php
<?php
echo htmlspecialchars('<b>Tom & Jerry</b>');
```

**Q4.** *(Multiple choice (several answers))* Which measures help against cross-site request forgery? (choose all that apply)

- A. A hidden CSRF token checked with hash_equals()
- B. Session cookies with SameSite=Lax or Strict
- C. Prepared statements
- D. Performing state changes only with POST/PUT/DELETE, never GET

**Q5.** *(Fill in the blank)* To defeat session fixation, call ______ immediately after a successful login.

**Q6.** *(Find the bug)* This lookup works in testing. What is wrong, and how do you fix it?

```php
<?php
$email = $_GET['email'];
$user = $pdo->query("SELECT * FROM users WHERE email = '$email'")->fetch();
```

**Q7.** *(Multiple choice (one answer))* Why compare secret tokens with `hash_equals()` instead of `===`?

- A. It is faster
- B. It ignores letter case
- C. It compares in constant time, preventing timing attacks
- D. It hashes both values with SHA-256 first

**Q8.** *(Short answer)* Why should a login form answer "invalid email or password" for both an unknown email and a wrong password?

**Q9.** *(True or false)* The `type` value in `$_FILES['avatar']` is reliable because PHP detects it from the file.

- True
- False

**Q10.** *(Multiple choice (one answer))* A user picks the sort column for a report. How do you put it into `ORDER BY` safely?

- A. Bind it with a :column placeholder
- B. Escape it with htmlspecialchars()
- C. Remove spaces and semicolons from it
- D. Look it up in an allow-list of permitted columns

---

## Answer key

Try every question before reading this part.

**Q1.** B (password_hash($password, PASSWORD_DEFAULT))  
`password_hash()` adds a random salt and uses a slow, tunable algorithm. MD5 and SHA-256 are fast general-purpose hashes; base64 is an encoding, not a hash.

**Q2.** False  
Each call generates a new random salt, so the hashes differ. That is why you must use `password_verify()` instead of comparing hashes.

**Q3.** &lt;b&gt;Tom &amp; Jerry&lt;/b&gt;  
`htmlspecialchars()` converts `<`, `>` and `&` into entities, so the browser shows the tags as text.

**Q4.** A (A hidden CSRF token checked with hash_equals()), B (Session cookies with SameSite=Lax or Strict), D (Performing state changes only with POST/PUT/DELETE, never GET)  
A secret per-session token compared with `hash_equals()`, `SameSite` cookies and never changing state with GET all help. Prepared statements protect against SQL injection, not CSRF.

**Q5.** session_regenerate_id(true)  
It issues a new session id and (with `true`) deletes the old session, so an id known to an attacker becomes useless.

**Q6.** The email is concatenated into the SQL string, allowing SQL injection. Use a prepared statement: `$stmt = $pdo->prepare('SELECT * FROM users WHERE email = ?'); $stmt->execute([$email]);`  
Any value inserted into SQL text can change the query; placeholders send the value separately as data.

**Q7.** C (It compares in constant time, preventing timing attacks)  
`===` can stop at the first different character, so response timing leaks how much of a guess was right. `hash_equals()` takes the same time regardless.

**Q8.** So attackers cannot discover which email addresses have accounts (user enumeration).  
Different messages reveal registered accounts, which helps targeted password guessing and phishing.

**Q9.** False  
The browser (or attacker) sends that value. Check the real content with `finfo` and use an extension allow-list.

**Q10.** D (Look it up in an allow-list of permitted columns)  
Placeholders only bind values, not identifiers. Mapping the user's choice through an allow-list of known column names is the safe approach.
