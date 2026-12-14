package main

import "fmt"

type Level int

const (
	Debug Level = iota
	Info
	Warn
	Error
)

type Permission uint8

const (
	Read Permission = 1 << iota
	Write
	Execute
)

const (
	_  = iota
	KB = 1 << (10 * iota)
	MB
	GB
)

const Pi = 3.14159

func main() {
	fmt.Println("levels:", Debug, Info, Warn, Error)
	fmt.Println("flags:", Read, Write, Execute)

	perm := Read | Execute
	fmt.Printf("perm=%03b canWrite=%t canExec=%t\n", perm, perm&Write != 0, perm&Execute != 0)

	fmt.Println("sizes:", KB, MB, GB)

	var r32 float32 = Pi
	area := Pi * 2 * 2
	fmt.Printf("%T %T %.2f\n", r32, area, area)

	const huge = 1 << 100
	fmt.Println(huge >> 98)
}
