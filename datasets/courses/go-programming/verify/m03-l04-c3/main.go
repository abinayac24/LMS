package main

import "fmt"

func main() {
	best, bestSteps := 0, -1
	for start := 1; start <= 10; start++ {
		n, steps := start, 0
		for n != 1 {
			if n%2 == 0 {
				n /= 2
			} else {
				n = 3*n + 1
			}
			steps++
		}
		fmt.Printf("%2d: %2d steps\n", start, steps)
		if steps > bestSteps {
			best, bestSteps = start, steps
		}
	}
	fmt.Println("longest:", best, "with", bestSteps, "steps")
}
