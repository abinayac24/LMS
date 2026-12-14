fn celsius_to_fahrenheit(c: f64) -> f64 {
    c * 9.0 / 5.0 + 32.0
}

fn is_leap_year(year: u32) -> bool {
    (year % 4 == 0 && year % 100 != 0) || year % 400 == 0
}

fn main() {
    assert_eq!(celsius_to_fahrenheit(0.0), 32.0);
    assert_eq!(celsius_to_fahrenheit(100.0), 212.0);
    assert!((celsius_to_fahrenheit(37.0) - 98.6).abs() < 1e-9);

    assert!(is_leap_year(2024));
    assert!(!is_leap_year(1900));
    assert!(is_leap_year(2000));
    assert_ne!(is_leap_year(2023), true);

    println!("37 C = {:.1} F", celsius_to_fahrenheit(37.0));
    println!("All checks passed.");
}
