## Learning objectives

- apply module creation, printing and formatting to a small complete program.

## Assignment: Personal profile printer

Write a program that prints a formatted profile card for a student and a summary table of three course scores with their average.

### Requirements

1. Create a module with `go mod init` and a `main.go` in package main.
2. Print a header line with the student's name and id using Printf.
3. Print a table of three courses: course name left-aligned in 12 columns, score right-aligned in 5 columns.
4. Compute and print the average score with one decimal place.
5. Code must be gofmt-formatted and pass `go vet` with no findings.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Program compiles and runs | 20 |
| Correct header and table formatting | 30 |
| Correct average with one decimal | 20 |
| Readable code, gofmt-formatted, vet-clean | 20 |
| Brief README note on how to run it | 10 |

### Hints

- Use `%-12s%5d` for each table row.
- Convert integers to float64 before dividing: `float64(total) / 3`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Profile printer

```go
package main

import "fmt"

func main() {
	name := "Ravi Kumar"
	id := "S1024"
	fmt.Printf("Student: %s (%s)\n", name, id)
	fmt.Println("-----------------")
	fmt.Printf("%-12s%5d\n", "Go", 88)
	fmt.Printf("%-12s%5d\n", "Databases", 75)
	fmt.Printf("%-12s%5d\n", "Networks", 92)
	total := 88 + 75 + 92
	fmt.Println("-----------------")
	fmt.Printf("%-12s%5.1f\n", "Average", float64(total)/3)
}
```

Expected output:

```text
Student: Ravi Kumar (S1024)
-----------------
Go             88
Databases      75
Networks       92
-----------------
Average      85.0
```

The total is 255; 255 / 3 = 85.0. `float64(total)` converts before dividing so the result keeps decimals.
