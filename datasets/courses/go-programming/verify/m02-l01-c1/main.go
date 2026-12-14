package main

import "fmt"

var appName = "inventory" // package-level: needs var

func main() {
	var count int
	var price float64
	var active bool
	var label string
	fmt.Printf("count=%d price=%v active=%t label=%q\n", count, price, active, label)

	var city string = "Pune"
	year := 2024
	ratio := 0.75
	fmt.Println(appName, city, year, ratio)

	a, b := 10, 20
	a, b = b, a
	fmt.Println("after swap:", a, b)

	var (
		width  = 8
		height = 3
	)
	fmt.Println("area:", width*height)
}
