package main

import (
	"fmt"
	"strconv"
)

func grade(score int) string {
	if score < 0 || score > 100 {
		return "invalid"
	}
	if score >= 90 {
		return "A"
	} else if score >= 75 {
		return "B"
	} else if score >= 50 {
		return "C"
	}
	return "F"
}

func main() {
	for _, s := range []int{95, 80, 50, 12, 140} {
		fmt.Println(s, grade(s))
	}

	for _, in := range []string{"42", "forty"} {
		if n, err := strconv.Atoi(in); err != nil {
			fmt.Println("not a number:", in)
		} else {
			fmt.Println("double:", n*2)
		}
	}

	stock := map[string]int{"pen": 4}
	if qty, ok := stock["pen"]; ok {
		fmt.Println("pen in stock:", qty)
	}
	if _, ok := stock["ink"]; !ok {
		fmt.Println("ink not stocked")
	}
}
