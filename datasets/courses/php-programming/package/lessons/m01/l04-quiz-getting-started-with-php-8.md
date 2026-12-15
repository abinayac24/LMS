## Learning objectives

Check your readiness with PHP 8 installation commands, PHP tags, output statements, and beginner syntax rules.

## Instructions

Answer all six questions from memory before checking the detailed Answer Key. Pay close attention to why PSR-12 omits closing tags and why double quotes differ from single quotes.

## Questions

**Q1.** *(Multiple choice (one answer))* Which command launches PHP's built-in development web server on port 8000 inside the current folder?

- A. php --serve 8000
- B. php -S localhost:8000
- C. php run http:8000
- D. composer server

**Q2.** *(True or false)* According to PSR-12, a file containing only PHP code should omit the closing `?>` tag at the bottom.

- True
- False

**Q3.** *(Multiple choice (one answer))* What happens when you write `echo 'Total: $price\n';` with single quotes in PHP?

- A. It prints the value of $price and a newline
- B. It triggers a syntax error
- C. It prints the literal text Total: $price\n
- D. It evaluates $price as 0

**Q4.** *(Find the bug)* A script prints `Parse error: syntax error, unexpected token "echo" on line 5` when line 5 is completely valid. Where is the bug usually located?

**Q5.** *(Short answer)* What is the difference between `echo` and `print` in PHP?

**Q6.** *(Fill in the blank)* Every variable name in PHP begins with the ____ character (symbol name or symbol).

---

## Answer key

Try every question before reading this part.

**Q1.** B (php -S localhost:8000)  
`php -S localhost:8000` serves requests locally for development testing.

**Q2.** True  
Omitting `?>` prevents accidental trailing whitespace from being sent to the browser before HTTP headers or sessions start.

**Q3.** C (It prints the literal text Total: $price\n)  
Single-quoted strings keep `$price` and `\n` literal; double quotes interpolate variables and escape sequences.

**Q4.** Check the previous non-empty line (line 4) for a missing semicolon `;` or unclosed quote/bracket.  
PHP reports the error only when the parser reaches the next unexpected token.

**Q5.** `echo` takes multiple comma-separated expressions and has no return value, whereas `print` takes one argument and always returns `1`.  
Most PHP codebases standardize on `echo` or `printf`.

**Q6.** $  
Variables always begin with `$`, e.g. `$userName`.
