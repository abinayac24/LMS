use std::env;

fn main() {
    let args: Vec<String> = env::args().collect();
    println!("Received {} extra argument(s).", args.len() - 1);
    for (i, arg) in args.iter().enumerate().skip(1) {
        println!("  {i}: {arg}");
    }
}
