## Learning objectives

- combine conditions and loops to solve classic problems,
- debug loop logic.

## Exercises

### Beginner: FizzBuzz 1-15
Print 1 to 15, but "Fizz" for multiples of 3, "Buzz" for multiples of 5 and "FizzBuzz" for both. Use a tagless switch.

### Intermediate: Primes below 30
Print all prime numbers below 30 using nested loops and `continue` with a label.

### Advanced: Collatz lengths
For starting values 1 to 10, compute the number of steps the Collatz sequence takes to reach 1
(n even: n/2; n odd: 3n+1) and print the value with the longest sequence.

### Debugging exercise
This loop should print the sum of the even numbers from 2 to 10 (30) but prints 0. Why?

```go
sum := 0
for i := 2; i <= 10; i += 2 {
    sum := sum + i
    _ = sum
}
fmt.Println(sum)
```

### Real-world scenario: retry with backoff plan
A client retries a failing request at most 5 times; the wait doubles from 100 ms and is capped at 1000 ms.
Print the planned wait for each attempt (no real sleeping needed).

## Solutions

#### Example: Solution: FizzBuzz

```go
package main

import "fmt"

func main() {
	for i := 1; i <= 15; i++ {
		switch {
		case i%15 == 0:
			fmt.Println("FizzBuzz")
		case i%3 == 0:
			fmt.Println("Fizz")
		case i%5 == 0:
			fmt.Println("Buzz")
		default:
			fmt.Println(i)
		}
	}
}
```

Expected output:

```text
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
```

The `i%15` case must come first; otherwise 15 would match `i%3 == 0` and print Fizz.

#### Example: Solution: primes with a labelled continue

```go
package main

import "fmt"

func main() {
next:
	for n := 2; n < 30; n++ {
		for d := 2; d*d <= n; d++ {
			if n%d == 0 {
				continue next
			}
		}
		fmt.Print(n, " ")
	}
	fmt.Println()
}
```

Expected output:

```text
2 3 5 7 11 13 17 19 23 29 
```

`continue next` abandons the divisor loop and moves on to the next candidate as soon as a divisor is found. Only divisors up to the square root are tested.

#### Example: Solution: Collatz lengths

```go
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
```

Expected output:

```text
 1:  0 steps
 2:  1 steps
 3:  7 steps
 4:  2 steps
 5:  5 steps
 6:  8 steps
 7: 16 steps
 8:  3 steps
 9: 19 steps
10:  6 steps
longest: 9 with 19 steps
```

A condition-only loop runs until n reaches 1; the outer loop tracks the best start value.

#### Example: Solution: retry backoff plan

```go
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
```

Expected output:

```text
attempt 1: wait 100 ms
attempt 2: wait 200 ms
attempt 3: wait 400 ms
attempt 4: wait 800 ms
attempt 5: wait 1000 ms
```

Doubling 800 gives 1600, which the cap reduces to 1000. Real clients also add random jitter.

### Debugging solution
`sum := sum + i` declares a **new** `sum` inside the loop body that shadows the outer one; the outer `sum` never
changes. Replace `:=` with `=` (and remove `_ = sum`): `sum += i`.
