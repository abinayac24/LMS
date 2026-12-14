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
