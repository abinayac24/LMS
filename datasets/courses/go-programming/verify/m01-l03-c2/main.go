package main

import "fmt"

func main() {
	name := "Asha"
	age := 21
	gpa := 3.456

	fmt.Printf("Name: %s, age: %d\n", name, age)
	fmt.Printf("GPA (2 decimals): %.2f\n", gpa)
	fmt.Printf("Padded: [%6d] [%-6s] [%8.3f]\n", age, name, gpa)
	fmt.Printf("Types: %T %T %T\n", name, age, gpa)
	fmt.Printf("Quoted: %q, any value: %v\n", name, []int{1, 2, 3})
	fmt.Print("Print ", "adds no newline", "\n")
	fmt.Println("Println", "adds spaces", 3, "and a newline")
}
