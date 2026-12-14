package main

import "fmt"

func main() {
	fmt.Printf("%-10s%8.2f\n", "Pen", 1.50)
	fmt.Printf("%-10s%8.2f\n", "Notebook", 3.25)
	fmt.Printf("%-10s%8.2f\n", "Backpack", 24.99)
	total := 1.50 + 3.25 + 24.99
	fmt.Printf("%-10s%8.2f\n", "Total", total)
}
