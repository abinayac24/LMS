fn main() {
    for n in [10, 64, 255] {
        println!("{:>3} = {:08b} = {:o} (octal) = {:#X}", n, n, n, n);
    }
}
