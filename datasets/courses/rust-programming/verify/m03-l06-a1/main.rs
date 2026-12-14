fn deg(tenths: i32) -> f64 {
    f64::from(tenths) / 10.0
}

fn main() {
    let week: [(&str, i32, i32, u16); 7] = [
        ("Mon", 52, 141, 0),
        ("Tue", 61, 158, 3),
        ("Wed", 44, 120, 12),
        ("Thu", -8, 97, 0),
        ("Fri", 15, 133, 1),
        ("Sat", 70, 189, 0),
        ("Sun", 66, 175, 5),
    ];

    println!("{:<4}{:>7}{:>7}{:>7}{:>6}", "Day", "Min", "Max", "Range", "Rain");
    let mut warmest = week[0];
    let mut coldest = week[0];
    let mut rain_total: u32 = 0;
    let mut dry_days = 0;
    let mut max_sum = 0;
    for day in week {
        let (name, min, max, rain) = day;
        println!("{:<4}{:>7.1}{:>7.1}{:>7.1}{:>6}", name, deg(min), deg(max), deg(max - min), rain);
        if max > warmest.2 {
            warmest = day;
        }
        if min < coldest.1 {
            coldest = day;
        }
        rain_total += u32::from(rain);
        if rain == 0 {
            dry_days += 1;
        }
        max_sum += max;
    }
    println!();
    println!("Warmest day:  {} ({:.1})", warmest.0, deg(warmest.2));
    println!("Coldest night: {} ({:.1})", coldest.0, deg(coldest.1));
    println!("Total rain: {rain_total} mm, dry days: {dry_days}");
    println!("Average maximum: {:.2}", f64::from(max_sum) / 10.0 / week.len() as f64);
}
