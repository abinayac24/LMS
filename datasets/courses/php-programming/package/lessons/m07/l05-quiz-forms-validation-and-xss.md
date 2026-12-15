## Learning objectives

- Check your understanding of request data, validation and output escaping.

## Questions

**Q1.** *(Multiple choice (one answer))* Which HTTP method should a login form use?

- A. GET
- B. POST
- C. Either, it makes no difference
- D. HEAD

**Q2.** *(True or false)* An unchecked checkbox is sent as an empty value.

- True
- False

**Q3.** *(Predict the output)* What does `var_dump(filter_var('0', FILTER_VALIDATE_INT));` print?

**Q4.** *(Multiple choice (one answer))* When should output be escaped?

- A. When it is received
- B. When it is saved
- C. When it is written into HTML
- D. Never, if validation passed

**Q5.** *(Multiple choice (several answers))* Which of these protect against stored XSS?

- A. htmlspecialchars on output
- B. Removing <script> with str_replace
- C. Client-side validation only
- D. A Content-Security-Policy as an extra layer

**Q6.** *(Fill in the blank)* Complete: `htmlspecialchars($s, ENT_QUOTES, '___')`

**Q7.** *(Find the bug)* A search page shows `Results for <?= $_GET['q'] ?>`. What is the bug?

**Q8.** *(Short answer)* Why is `in_array($v, $allowed)` without the third argument risky?

**Q9.** *(True or false)* `mb_strlen` counts characters while `strlen` counts bytes.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** B (POST)  
POST keeps credentials out of the URL, browser history and server logs.

**Q2.** False  
Unchecked checkboxes are not sent at all; test with `isset`.

**Q3.** int(0)  
The string is a valid integer; the result `0` is falsy, so compare with `=== false`.

**Q4.** C (When it is written into HTML)  
Escaping depends on the output context, so it is done where the data is written.

**Q5.** A (htmlspecialchars on output), D (A Content-Security-Policy as an extra layer)  
Escaping on output and a Content-Security-Policy reduce XSS risk; removing `<script>` with `str_replace` is easy to bypass, and client-side validation is not under the server's control.

**Q6.** UTF-8  
Always name the character set.

**Q7.** The value is output without escaping, so `?q=<script>...` runs script (reflected XSS).  
Wrap it with `htmlspecialchars(..., ENT_QUOTES, 'UTF-8')`.

**Q8.** Loose comparison can treat different values as equal (for example `'1e1'` and `'10'`).  
Pass `true` for strict comparison.

**Q9.** True  
For UTF-8 text with accents or non-Latin letters the two differ.
