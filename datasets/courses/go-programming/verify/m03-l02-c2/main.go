package main

import "fmt"

func dayType(day string) string {
	switch day {
	case "Sat", "Sun":
		return "weekend"
	case "Mon", "Tue", "Wed", "Thu", "Fri":
		return "weekday"
	default:
		return "unknown"
	}
}

func bmiCategory(bmi float64) string {
	switch {
	case bmi < 18.5:
		return "underweight"
	case bmi < 25:
		return "normal"
	case bmi < 30:
		return "overweight"
	default:
		return "obese"
	}
}

func main() {
	fmt.Println(dayType("Sun"), dayType("Wed"), dayType("Holiday"))
	fmt.Println(bmiCategory(17.0), bmiCategory(22.4), bmiCategory(31))

	level := 2
	switch level {
	case 3:
		fmt.Println("  full access")
		fallthrough
	case 2:
		fmt.Println("  write access")
		fallthrough
	case 1:
		fmt.Println("  read access")
	}
}
