## Learning objectives

- check your understanding of strings and regular expressions.

## Questions

**Q1.** *(Predict the output)* What does this print?

```js
console.log("JavaScript".slice(-6));
```

**Q2.** *(True or false)* `s.toUpperCase()` changes the string stored in `s`.

- True
- False

**Q3.** *(Multiple choice (one answer))* Which call replaces every comma in `s`?

- A. s.replace(",", ";")
- B. s.replace(",")
- C. s.split(",")
- D. s.replaceAll(",", ";")

**Q4.** *(Predict the output)* What does this print?

```js
console.log("a12b7".match(/\d+/g));
```

**Q5.** *(Fill in the blank)* The regex anchor that matches the end of the string is ______.

**Q6.** *(Multiple choice (several answers))* Which strings does `/^[A-Z]\d{2}$/` match?

- A. A12
- B. a12
- C. AB1
- D. Z99
- E. A123

**Q7.** *(Find the bug)* This should mask every digit but prints `card 1234`. Fix it.

```js
const s = "card 1234";
console.log(s.replace("\d", "*"));
```

**Q8.** *(Short answer)* Why should validation regexes use `^` and `$`?

**Q9.** *(Predict the output)* What does this print?

```js
console.log("😀".length);
```

**Q10.** *(Multiple choice (one answer))* Which regex flag makes `.match()` return all matches instead of stopping at the first match?

- A. g
- B. i
- C. m
- D. s

---

## Answer key

Try every question before reading this part.

**Q1.** `Script`  
A negative start counts from the end.

**Q2.** False  
Strings are immutable; the method returns a new string.

**Q3.** D (s.replaceAll(",", ";"))  
Both `replaceAll` and a global regex replace all occurrences; B uses a string, which replaces only the first.

**Q4.** `[ '12', '7' ]`  
With `g`, match returns every run of digits.

**Q5.** `$`  
`^` matches the start.

**Q6.** A (A12), D (Z99)  
One upper-case letter followed by exactly two digits and nothing else.

**Q7.** Use a regex with the `g` flag: `s.replace(/\d/g, "*")`. The string "\d" is just "d".  
A string pattern is matched literally and only once.

**Q8.** Without anchors the regex matches if any part of the input fits, so invalid input that merely contains a valid part is accepted.  
Anchors force the whole string to match.

**Q9.** `2`  
`"😀"` is one code point stored as two UTF-16 code units.

**Q10.** A (g)  
The `g` (global) flag finds every match in the string rather than just the first.
