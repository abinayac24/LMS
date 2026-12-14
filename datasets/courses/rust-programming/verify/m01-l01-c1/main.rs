fn main() {
    let prices = [12.50, 3.25, 8.00];
    let total: f64 = prices.iter().sum();
    println!("Items: {}", prices.len());
    println!("Total: {total:.2}");
    println!("Average: {:.2}", total / prices.len() as f64);
}
