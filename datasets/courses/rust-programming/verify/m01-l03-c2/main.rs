fn main() {
    let language = "Rust";
    let year = 2015;
    let summary = format!("{language} 1.0 was released in {year}.");
    println!("{summary}");

    print!("Counting: ");
    for i in 1..=3 {
        print!("{i} ");
    }
    println!();

    let width = 12;
    println!("[{language:>width$}]");
    println!("[{:>1$}]", "right", width);
}
