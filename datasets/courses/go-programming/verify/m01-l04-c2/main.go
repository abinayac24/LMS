package main

import "fmt"

func main() {
	service := "orders"
	version := "1.4.2"
	env := "staging"

	line := "=============================="
	fmt.Println(line)
	fmt.Printf("= %-26s =\n", "service: "+service)
	fmt.Printf("= %-26s =\n", "version: "+version)
	fmt.Printf("= %-26s =\n", "env:     "+env)
	fmt.Println(line)
}
