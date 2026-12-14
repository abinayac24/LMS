package main

import "fmt"

func main() {
	const maxAttempts = 5
	wait := 100
	for attempt := 1; attempt <= maxAttempts; attempt++ {
		fmt.Printf("attempt %d: wait %d ms\n", attempt, wait)
		wait *= 2
		if wait > 1000 {
			wait = 1000
		}
	}
}
