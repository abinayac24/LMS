package main

import "fmt"

func check(label string, result bool) bool {
	fmt.Println("  evaluated", label)
	return result
}

func main() {
	a, b := 17, 5
	fmt.Println(a+b, a-b, a*b, a/b, a%b)
	fmt.Println(2+3*4, (2+3)*4, 1<<3+1)

	fmt.Println(a > b, a == b, a != b && b > 0)

	x := 12 // 1100
	y := 10 // 1010
	fmt.Printf("%04b %04b %04b %04b\n", x&y, x|y, x^y, x&^y)

	n := 10
	n += 5
	n *= 2
	n %= 7
	n++
	fmt.Println("n =", n)

	fmt.Println("AND with false first:")
	fmt.Println(check("left", false) && check("right", true))
	fmt.Println("OR with true first:")
	fmt.Println(check("left", true) || check("right", false))

	s := "go"
	fmt.Println(s+"lang", "go" < "gopher")
}
