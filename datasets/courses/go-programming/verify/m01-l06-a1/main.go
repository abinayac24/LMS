package main

import "fmt"

func main() {
	name := "Ravi Kumar"
	id := "S1024"
	fmt.Printf("Student: %s (%s)\n", name, id)
	fmt.Println("-----------------")
	fmt.Printf("%-12s%5d\n", "Go", 88)
	fmt.Printf("%-12s%5d\n", "Databases", 75)
	fmt.Printf("%-12s%5d\n", "Networks", 92)
	total := 88 + 75 + 92
	fmt.Println("-----------------")
	fmt.Printf("%-12s%5.1f\n", "Average", float64(total)/3)
}
