package main

import (
	"fmt"
	"strconv"
)

func main() {
	inputs := []string{"12", "7", "x9", "30"}
	sum, bad := 0, 0
	for _, s := range inputs {
		n, err := strconv.Atoi(s)
		if err != nil {
			bad++
			continue
		}
		sum += n
	}
	fmt.Println("sum:", sum, "invalid:", bad)
}
