## Learning objectives

- check operators, precedence, if/switch and loops.

Answer every question on paper or in a scratch file first; the answer key with explanations is at the end.

## Questions

**Q1.** *(Predict the output)* What does this print?

```go
package main

import "fmt"

func main() {
	fmt.Println(1<<3 + 1)
}
```

**Q2.** *(True or false)* Go switch cases fall through to the next case unless you write break.

- True
- False

**Q3.** *(Multiple choice (one answer))* Which is Go's equivalent of a while loop?

- A. while cond { }
- B. for cond { }
- C. loop cond { }
- D. do { } while cond

**Q4.** *(Multiple choice (several answers))* Which statements are valid Go?

- A. i++
- B. j = i++
- C. ++i
- D. i += 1

**Q5.** *(Predict the output)* What does this print?

```go
package main

import "fmt"

func main() {
	for i := 1; i < 10; i++ {
		if i%2 == 0 {
			continue
		}
		if i == 5 {
			break
		}
		fmt.Print(i, " ")
	}
}
```

**Q6.** *(Fill in the blank)* To leave an outer loop from inside an inner loop, put a ____ before the outer loop and write `break name`.

**Q7.** *(Find the bug)* This program sometimes prints keys in a different order each run. Why, and how do you fix it?

```go
m := map[string]int{"a": 1, "b": 2, "c": 3}
for k, v := range m {
	fmt.Println(k, v)
}
```

**Q8.** *(Multiple choice (one answer))* What does `fallthrough` do?

- A. Re-evaluates the switch value
- B. Exits the switch
- C. Runs the next case body unconditionally
- D. Jumps to default

**Q9.** *(Short answer)* Why is `i < len(s) && s[i] == 'x'` safe even when i equals len(s)?

**Q10.** *(True or false)* In Go 1.22 modules, each loop iteration gets its own copy of the loop variable.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** 9  
`<<` has the same precedence as `*`, so `1<<3 + 1` is 8 + 1.

**Q2.** False  
Go cases never fall through implicitly; `fallthrough` must be explicit.

**Q3.** B (for cond { })  
`for cond { }` is the while form.

**Q4.** A (i++), D (i += 1)  
`i++` is a statement; it cannot be used as an expression, and `++i` does not exist.

**Q5.** 1 3   
continue skips even values; break stops at 5 before printing it.

**Q6.** label  
Labels name a statement so break/continue can target it.

**Q7.** Map iteration order is randomised; collect the keys, sort them, then range over the sorted slice.  
Go randomises map order on purpose so code does not depend on it.

**Q8.** C (Runs the next case body unconditionally)  
It transfers control to the next case's body without evaluating that case's expression.

**Q9.** Short-circuit evaluation: if the left side is false the right side (the indexing) is never evaluated.  
&& only evaluates its right operand when the left is true.

**Q10.** True  
This change fixed the classic closure-capture bug.
