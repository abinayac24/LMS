fn percentage(correct: u32, total: u32) -> f64 {
    if total == 0 {
        0.0
    } else {
        f64::from(correct) * 100.0 / f64::from(total)
    }
}

fn main() {
    println!("{:.1}%", percentage(17, 20));
    println!("{:.1}%", percentage(2, 3));
    println!("{:.1}%", percentage(0, 0));

    let readings: [u8; 6] = [200, 255, 180, 240, 90, 201];
    let mut sum: u32 = 0;
    let mut high = 0;
    for r in readings {
        sum += u32::from(r);
        if r > 200 {
            high += 1;
        }
    }
    println!("sum = {sum}, average = {:.2}, above 200 = {high}", f64::from(sum) / readings.len() as f64);
}
