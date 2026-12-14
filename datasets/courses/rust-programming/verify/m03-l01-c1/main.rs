const MAX_LEVEL: u32 = 3;

fn main() {
    let name = "Ada";
    let mut level = 1;
    println!("{name} starts at level {level}");

    while level < MAX_LEVEL {
        level += 1;
        println!("{name} reached level {level}");
    }

    let points = "120";
    let points: u32 = points.parse().unwrap();
    let points = points + 30;
    println!("Points after bonus: {points}");

    let message = "outer";
    {
        let message = "inner";
        println!("In the block: {message}");
    }
    println!("After the block: {message}");
}
