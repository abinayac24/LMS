fn main() {
    let code = "RUST-101";
    let title = "Rust Programming";
    let (m1, h1) = ("Getting Started", 3.0);
    let (m2, h2) = ("Cargo and the Toolchain", 3.5);
    let (m3, h3) = ("Variables and Data Types", 4.0);
    let (m4, h4) = ("Functions and Control Flow", 4.5);

    let edge = format!("+{}+", "-".repeat(38));
    println!("{edge}");
    println!("|{:^38}|", code);
    println!("|{:^38}|", title);
    println!("{edge}");

    println!("{:>2} {:<28}{:>6.1}", 1, m1, h1);
    println!("{:>2} {:<28}{:>6.1}", 2, m2, h2);
    println!("{:>2} {:<28}{:>6.1}", 3, m3, h3);
    println!("{:>2} {:<28}{:>6.1}", 4, m4, h4);
    println!("{:>31}{:>6.1}", "Total", h1 + h2 + h3 + h4);
}
