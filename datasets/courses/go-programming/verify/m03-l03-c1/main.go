package main

import (
	"fmt"
	"sort"
)

func main() {
	for i := 0; i < 3; i++ {
		fmt.Print(i, " ")
	}
	fmt.Println()

	n := 1
	for n < 100 {
		n *= 3
	}
	fmt.Println("first power of 3 >= 100:", n)

	count := 0
	for {
		count++
		if count == 4 {
			break
		}
	}
	fmt.Println("count:", count)

	for i := range 3 {
		fmt.Print("r", i, " ")
	}
	fmt.Println()

	langs := []string{"Go", "Rust", "Zig"}
	for i, l := range langs {
		fmt.Printf("%d=%s ", i, l)
	}
	fmt.Println()

	ages := map[string]int{"zoe": 31, "amit": 25, "li": 40}
	keys := make([]string, 0, len(ages))
	for k := range ages {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		fmt.Println(k, ages[k])
	}
}
