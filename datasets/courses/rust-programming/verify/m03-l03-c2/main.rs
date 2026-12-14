fn main() {
    let temps = [18.5, 21.0, 19.25, 23.5, 20.0];
    let days = ["Mon", "Tue", "Wed", "Thu", "Fri"];

    let mut total = 0.0;
    for (i, t) in temps.iter().enumerate() {
        println!("{:<3} {:>6.2}", days[i], t);
        total += t;
    }
    println!("average: {:.2}", total / temps.len() as f64);

    let index = 7;
    match days.get(index) {
        Some(day) => println!("day {index} is {day}"),
        None => println!("there is no day {index}"),
    }

    let mut scores = [40, 95, 72, 88];
    scores.sort();
    println!("sorted: {:?}", scores);
    println!("contains 72? {}", scores.contains(&72));

    let grid = [[1, 2, 3], [4, 5, 6]];
    println!("grid[1][2] = {}, rows = {}, cols = {}", grid[1][2], grid.len(), grid[0].len());
}
