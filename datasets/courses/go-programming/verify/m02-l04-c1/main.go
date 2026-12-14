package main

import "fmt"

func main() {
	for _, c := range []float64{0, 25, 100} {
		f := c*9/5 + 32
		fmt.Printf("%5.1f C = %5.1f F\n", c, f)
	}
}
