## Learning objectives

- apply conditions, switch and loops to process a class result list.

## Assignment: Grade report generator

Process a fixed list of student names and scores. Print each student's letter grade, then a summary with the class average, the highest and lowest scores, and how many students received each grade (in the order A, B, C, D, F).

### Requirements

1. Store names and scores in two parallel slices (or one slice of structs if you have read ahead).
2. Grade with a tagless switch: A >= 90, B >= 80, C >= 70, D >= 60, otherwise F.
3. Compute average (two decimals), highest and lowest with their student names.
4. Print grade counts in the fixed order A, B, C, D, F (not map order).
5. Skip and report any score outside 0-100 without counting it.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct grading logic | 25 |
| Correct statistics | 25 |
| Invalid score handling | 15 |
| Deterministic, well-formatted output | 20 |
| Code clarity | 15 |

### Hints

- Initialise min/max from the first valid score, or use a flag.
- Keep a `[]string{"A","B","C","D","F"}` for printing order.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Grade report

```go
package main

import "fmt"

func letter(score int) string {
	switch {
	case score >= 90:
		return "A"
	case score >= 80:
		return "B"
	case score >= 70:
		return "C"
	case score >= 60:
		return "D"
	default:
		return "F"
	}
}

func main() {
	names := []string{"Asha", "Ben", "Chen", "Dina", "Eli", "Fay"}
	scores := []int{91, 78, 105, 64, 85, 42}

	counts := map[string]int{}
	total, valid := 0, 0
	hiName, loName := "", ""
	hi, lo := -1, 101
	for i, s := range scores {
		if s < 0 || s > 100 {
			fmt.Printf("%-5s invalid score %d skipped\n", names[i], s)
			continue
		}
		g := letter(s)
		counts[g]++
		fmt.Printf("%-5s %3d %s\n", names[i], s, g)
		total += s
		valid++
		if s > hi {
			hi, hiName = s, names[i]
		}
		if s < lo {
			lo, loName = s, names[i]
		}
	}
	fmt.Printf("average: %.2f\n", float64(total)/float64(valid))
	fmt.Printf("highest: %s %d, lowest: %s %d\n", hiName, hi, loName, lo)
	for _, g := range []string{"A", "B", "C", "D", "F"} {
		fmt.Printf("%s:%d ", g, counts[g])
	}
	fmt.Println()
}
```

Expected output:

```text
Asha   91 A
Ben    78 C
Chen  invalid score 105 skipped
Dina   64 D
Eli    85 B
Fay    42 F
average: 72.00
highest: Asha 91, lowest: Fay 42
A:1 B:1 C:1 D:1 F:1 
```

Valid scores: 91+78+64+85+42 = 360, 360/5 = 72.00. A missing map key reads as 0, so `counts[g]++` needs no initialisation, and printing iterates over a fixed slice of grades, not the map.
