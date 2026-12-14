fn main() {
    println!("{:>4}{:>4}{:>4}", "n", "n^2", "n^3");
    for n in 1..=5 {
        println!("{:>4}{:>4}{:>4}", n, n * n, n * n * n);
    }
}
