## Learning objectives

- test your understanding of string immutability, `StringBuilder`, `StringComparison`, `CultureInfo.InvariantCulture`, `Regex`, and `ReadOnlySpan<char>`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Why should you use `StringBuilder` when assembling thousands of strings inside a loop?

- A. StringBuilder encrypts strings
- B. Repeated string += causes O(N^2) allocations while StringBuilder buffers mutations
- C. StringBuilder runs on a background thread
- D. string cannot hold > 256 characters

**Q2.** *(True or false)* Calling `s.Trim();` modifies `s` in place without needing assignment.

- True
- False

**Q3.** *(Fill in the blank)* Which `StringComparison` value performs fast, locale-independent case-insensitive comparison?

**Q4.** *(Multiple choice (one answer))* What does `line.AsSpan(0, 4)` return?

- A. A new string copy
- B. A char[] array
- C. A zero-allocation ReadOnlySpan<char>
- D. A StringBuilder

**Q5.** *(Find the bug)* Why does `Regex.IsMatch("ID:AB-123!", @"[A-Z]{2}-\d{3}")` return `true` even though the whole input is invalid?

**Q6.** *(Multiple choice (one answer))* Why pass `CultureInfo.InvariantCulture` when parsing CSV decimals like `"12.50"`?

- A. To guarantee '.' is used as the decimal separator regardless of OS locale
- B. To round numbers automatically
- C. To skip whitespace validation
- D. To support hexadecimal

**Q7.** *(Short answer)* Explain one advantage of C# 11 raw string literals (`"""..."""`) over regular quoted strings.

---

## Answer key

Try every question before reading this part.

**Q1.** B (Repeated string += causes O(N^2) allocations while StringBuilder buffers mutations)  
`string` is immutable, so repeated `+` copies the entire growing string on every iteration; `StringBuilder` uses a mutable buffer.

**Q2.** False  
Strings are immutable in C#; you must write `s = s.Trim();`.

**Q3.** StringComparison.OrdinalIgnoreCase  
`OrdinalIgnoreCase` compares characters without culture-specific casing surprises.

**Q4.** C (A zero-allocation ReadOnlySpan<char>)  
`AsSpan` returns a `ReadOnlySpan<char>` slice referencing the existing string memory with zero heap allocation.

**Q5.** Without `^` and `$` anchors, `Regex.IsMatch` succeeds if *any* substring matches. Write `@"^[A-Z]{2}-\d{3}$"`.  
Always anchor whole-string validation patterns with `^` and `$`.

**Q6.** A (To guarantee '.' is used as the decimal separator regardless of OS locale)  
Some OS locales expect a comma `"12,50"` by default; `InvariantCulture` always uses `.` consistently across every machine.

**Q7.** Raw string literals preserve embedded double quotes, backslashes, and multi-line indentation verbatim without needing `\"` or `\\` escape sequences.  
Ideal for JSON, SQL, and regex snippets.
