package main

import "fmt"

func main() {
	for i := 1; i <= 10; i++ {
		if i%2 == 0 {
			continue
		}
		if i > 7 {
			break
		}
		fmt.Print(i, " ")
	}
	fmt.Println()

	grid := [][]int{{1, 2, 3}, {4, -1, 6}, {7, 8, 9}}
search:
	for r, row := range grid {
		for c, v := range row {
			if v < 0 {
				fmt.Printf("negative at row %d col %d\n", r, c)
				break search
			}
		}
	}

	nums := []int{1, 2, 3}
	for _, v := range nums {
		v *= 10
	}
	fmt.Println("unchanged:", nums)
	for i := range nums {
		nums[i] *= 10
	}
	fmt.Println("changed:", nums)
}
