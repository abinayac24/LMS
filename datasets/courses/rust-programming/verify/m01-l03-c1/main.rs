fn main() {
    let name = "Widget";
    let quantity = 7;
    let price = 3.5;

    println!("Hello, Rust!");
    println!("{} x {} at {:.2} each", quantity, name, price);
    println!("[{:<10}] [{:>6}] [{:^7}]", name, quantity, "ok");
    println!("Code: {:05}  hex: {:x}  binary: {:b}", 42, 255, 5);
    println!("Total: {:.2}", quantity as f64 * price);
    println!("Debug view of the name: {:?}", name);
    println!("Braces are written as {{}}");
}
