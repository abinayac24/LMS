## Learning objectives

- check your understanding of declarations, zero values, conversions, strings and constants.

Answer every question on paper or in a scratch file first; the answer key with explanations is at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* What is the zero value of a `string`?

- A. nil
- B. " " (a space)
- C. "" (empty string)
- D. undefined

**Q2.** *(Predict the output)* What does this print?

```go
package main

import "fmt"

func main() {
	fmt.Println(7/2, 7%2)
}
```

**Q3.** *(True or false)* `x := 5` can be used at package level.

- True
- False

**Q4.** *(Multiple choice (several answers))* Which expressions compile when `a` is `int` and `b` is `int64`?

- A. a + b
- B. int64(a) + b
- C. a + int(b)
- D. a + b + 0

**Q5.** *(Predict the output)* What does this print?

```go
package main

import (
	"fmt"
	"unicode/utf8"
)

func main() {
	s := "ñoño"
	fmt.Println(len(s), utf8.RuneCountInString(s))
}
```

**Q6.** *(Fill in the blank)* `strconv.____("42")` converts the string to the int 42.

**Q7.** *(Multiple choice (one answer))* In `const ( A = iota * 10; B; C )`, what is C?

- A. 2
- B. 3
- C. 10
- D. 20

**Q8.** *(Find the bug)* Why does `var price = 10; label := string(price)` not give "10"?

**Q9.** *(Short answer)* Why should money not be stored in float64?

**Q10.** *(True or false)* A typed constant `const N int = 3` can be added to an `int64` variable without conversion.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** C ("" (empty string))  
Strings are never nil; their zero value is the empty string.

**Q2.** 3 1  
Integer division truncates (7/2 = 3) and 7 % 2 is 1.

**Q3.** False  
Short declarations are only allowed inside functions.

**Q4.** B (int64(a) + b), C (a + int(b))  
Go requires explicit conversion between distinct numeric types.

**Q5.** 6 4  
`len` counts bytes: "ñ" is two bytes, so "ñoño" has 6 bytes and 4 runes.

**Q6.** Atoi  
Atoi (ASCII to integer) returns the int and an error.

**Q7.** D (20)  
iota is 2 on the third line and the expression `iota * 10` is repeated: 20.

**Q8.** string(int) converts a code point to a character (here a newline), not a decimal number; use strconv.Itoa.  
go vet flags this conversion; strconv.Itoa(price) or fmt.Sprint(price) produce "10".

**Q9.** Binary floating point cannot represent most decimal fractions exactly, so sums drift; use integer cents.  
For example 0.1 + 0.2 is 0.30000000000000004.

**Q10.** False  
Typed constants keep their type; only untyped constants adapt.
