## Learning objectives

- combine constants, conversions, strconv and formatted output in one program.

## Assignment: Storage unit converter

Write a program that converts a list of storage sizes given as strings in bytes into the largest sensible unit (B, KB, MB, GB) using constants built with iota, and reports invalid inputs.

### Requirements

1. Define KB, MB and GB with iota (powers of 1024).
2. Parse each input with strconv.ParseInt and report invalid entries without stopping.
3. Print each valid size with two decimals and the chosen unit.
4. Print a final line with the number of valid and invalid inputs.
5. No float equality comparisons; all conversions explicit.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Constants with iota | 20 |
| Correct parsing and error handling | 25 |
| Correct unit selection and formatting | 30 |
| Summary line | 10 |
| Code quality and naming | 15 |

### Hints

- Compare the int64 value with GB, then MB, then KB.
- Convert with float64(n)/float64(GB).

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Storage converter

```go
package main

import (
	"fmt"
	"strconv"
)

const (
	_  = iota
	KB = 1 << (10 * iota)
	MB
	GB
)

func main() {
	inputs := []string{"512", "2048", "5242880", "3221225472", "ten"}
	valid, invalid := 0, 0
	for _, in := range inputs {
		n, err := strconv.ParseInt(in, 10, 64)
		if err != nil {
			fmt.Printf("%-12s invalid\n", in)
			invalid++
			continue
		}
		valid++
		switch {
		case n >= GB:
			fmt.Printf("%-12s %.2f GB\n", in, float64(n)/float64(GB))
		case n >= MB:
			fmt.Printf("%-12s %.2f MB\n", in, float64(n)/float64(MB))
		case n >= KB:
			fmt.Printf("%-12s %.2f KB\n", in, float64(n)/float64(KB))
		default:
			fmt.Printf("%-12s %d B\n", in, n)
		}
	}
	fmt.Printf("valid: %d, invalid: %d\n", valid, invalid)
}
```

Expected output:

```text
512          512 B
2048         2.00 KB
5242880      5.00 MB
3221225472   3.00 GB
ten          invalid
valid: 4, invalid: 1
```

The `switch` with no expression (Module 3) tests conditions in order, so the largest matching unit wins. 5242880 = 5 x 1048576 and 3221225472 = 3 x 1073741824.
