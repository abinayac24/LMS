package main

import (
	"fmt"
	"math"
)

func main() {
	fmt.Println(7/2, -7/2, 7%3, -7%3)
	fmt.Println(7.0/2, float64(7)/2)

	var small int8 = math.MaxInt8
	small++
	fmt.Println("int8 overflow:", small)

	var u uint8 = 0
	u--
	fmt.Println("uint8 underflow:", u)

	f := 3.99
	fmt.Println("truncated:", int(f))

	a := 0.1
	b := 0.2
	fmt.Println(a+b == 0.3, a+b)
	fmt.Printf("%.2f\n", a+b)

	cents := 1999 + 501
	fmt.Printf("total: %d.%02d\n", cents/100, cents%100)
}
