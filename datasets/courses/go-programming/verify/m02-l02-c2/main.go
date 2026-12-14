package main

import (
	"fmt"
	"strconv"
	"unicode/utf8"
)

func main() {
	s := "Café"
	fmt.Println("bytes:", len(s), "runes:", utf8.RuneCountInString(s))
	fmt.Println("first byte:", s[0], string(s[0]))

	for i, r := range s {
		fmt.Printf("%d:%c(%d) ", i, r, r)
	}
	fmt.Println()

	runes := []rune("Go!")
	for i, j := 0, len(runes)-1; i < j; i, j = i+1, j-1 {
		runes[i], runes[j] = runes[j], runes[i]
	}
	fmt.Println("reversed:", string(runes))

	n, err := strconv.Atoi("123")
	fmt.Println(n+1, err)
	_, err = strconv.Atoi("12a")
	fmt.Println("error:", err)
	fmt.Println(strconv.Itoa(99) + "!")
	fmt.Println(strconv.FormatInt(255, 2), strconv.Quote("tab\there"))
}
