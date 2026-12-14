package main

import (
	"fmt"
	"strconv"
)

const (
	_  = iota
	KB = 1 << (10 * iota)
	MB
	GB
)

func main() {
	inputs := []string{"512", "2048", "5242880", "3221225472", "ten"}
	valid, invalid := 0, 0
	for _, in := range inputs {
		n, err := strconv.ParseInt(in, 10, 64)
		if err != nil {
			fmt.Printf("%-12s invalid\n", in)
			invalid++
			continue
		}
		valid++
		switch {
		case n >= GB:
			fmt.Printf("%-12s %.2f GB\n", in, float64(n)/float64(GB))
		case n >= MB:
			fmt.Printf("%-12s %.2f MB\n", in, float64(n)/float64(MB))
		case n >= KB:
			fmt.Printf("%-12s %.2f KB\n", in, float64(n)/float64(KB))
		default:
			fmt.Printf("%-12s %d B\n", in, n)
		}
	}
	fmt.Printf("valid: %d, invalid: %d\n", valid, invalid)
}
