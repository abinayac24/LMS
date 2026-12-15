## Learning objectives

- Check your understanding of cookies, session security and CSRF defences.
- Explain, in your own words, where each kind of data should live.

## Questions

**Q1.** *(Multiple choice (one answer))* Where is session data stored by default?

- A. In the cookie
- B. In the URL
- C. On the server
- D. In the browser's local storage

**Q2.** *(True or false)* A cookie set with `setcookie()` is immediately available in `$_COOKIE` during the same request.

- True
- False

**Q3.** *(Multiple choice (one answer))* Which call defeats session fixation at login?

- A. session_destroy()
- B. session_regenerate_id(true)
- C. session_start()
- D. setcookie('PHPSESSID', '')

**Q4.** *(Multiple choice (several answers))* Which cookie attributes help against XSS and CSRF damage?

- A. Path
- B. HttpOnly
- C. Secure
- D. SameSite

**Q5.** *(Fill in the blank)* A CSRF token should be generated with `bin2hex(___(32))`.

**Q6.** *(Find the bug)* This check is vulnerable in a subtle way. What should replace `==`?

```php
if ($_SESSION['csrf'] == $_POST['csrf']) { save(); }
```

**Q7.** *(Short answer)* Why must a state-changing action never use GET?

**Q8.** *(Predict the output)* What does this print?

```php
$_COOKIE = ['visits' => '1'];
var_dump($_COOKIE['visits']);
```

**Q9.** *(True or false)* Storing the user's role in a cookie is safe if the page escapes it on output.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** C (On the server)  
Only the session id travels in the cookie; the data stays on the server.

**Q2.** False  
`$_COOKIE` contains what the browser sent with the request; the new cookie appears on the next one.

**Q3.** B (session_regenerate_id(true))  
A new id after authentication makes any id an attacker planted useless.

**Q4.** B (HttpOnly), C (Secure), D (SameSite)  
`HttpOnly` hides the cookie from scripts, `Secure` limits it to HTTPS, and `SameSite` limits cross-site sending. `Path` only selects URLs.

**Q5.** random_bytes  
`random_bytes` returns cryptographically secure bytes.

**Q6.** `hash_equals($session['csrf'], $post['csrf'])`  
A plain comparison can leak timing information and, with loose comparison, accept unexpected values.

**Q7.** Links, images and prefetching can trigger GET requests without user intent, and tokens in URLs leak.  
GET must be safe and repeatable; use POST with a CSRF token.

**Q8.** string(1) "1"  
Cookie values are always strings.

**Q9.** False  
Escaping protects output, not integrity: the user can edit the cookie. Keep roles on the server.
