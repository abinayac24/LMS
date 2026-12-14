fn min_max(values: [i32; 5]) -> (i32, i32) {
    let mut lo = values[0];
    let mut hi = values[0];
    for v in values {
        if v < lo {
            lo = v;
        }
        if v > hi {
            hi = v;
        }
    }
    (lo, hi)
}

fn main() {
    let employee = ("Grace", 42, 5150.75);
    println!("{} is {} years old", employee.0, employee.1);

    let (name, _, salary) = employee;
    println!("{name} earns {salary:.2}");

    let (lo, hi) = min_max([7, -3, 12, 0, 5]);
    println!("min = {lo}, max = {hi}, range = {}", hi - lo);

    let nothing = ();
    println!("unit value: {:?}", nothing);
}
