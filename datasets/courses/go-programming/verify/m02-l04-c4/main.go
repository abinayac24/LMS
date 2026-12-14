package main

import "fmt"

func main() {
	const taxPercent = 18
	price := 1999
	tax := (price*taxPercent + 50) / 100
	total := price + tax
	fmt.Printf("price: %d.%02d\n", price/100, price%100)
	fmt.Printf("tax:   %d.%02d\n", tax/100, tax%100)
	fmt.Printf("total: %d.%02d\n", total/100, total%100)
}
