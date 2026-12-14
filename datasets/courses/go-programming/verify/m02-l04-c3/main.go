package main

import (
	"fmt"
	"unicode/utf8"
)

func main() {
	w := "naïve"
	fmt.Println("bytes:", len(w), "runes:", utf8.RuneCountInString(w))
	for i, r := range w {
		fmt.Printf("offset %d: %c (%d byte(s))\n", i, r, utf8.RuneLen(r))
	}
}
