package main

import "fmt"

func main() {
	total := 0
	for i := 1; i <= 3; i++ {
		total := total + i // declares a NEW total that shadows the outer one
		fmt.Println("inner total:", total)
	}
	fmt.Println("outer total:", total)

	sum := 0
	for i := 1; i <= 3; i++ {
		sum = sum + i // assigns to the outer variable
	}
	fmt.Println("sum:", sum)
}
