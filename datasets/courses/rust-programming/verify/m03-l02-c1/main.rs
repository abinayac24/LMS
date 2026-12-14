fn main() {
    let small: u8 = 250;
    println!("u8 range: {} to {}", u8::MIN, u8::MAX);
    println!("i32 max: {}", i32::MAX);
    println!("checked:    {:?}", small.checked_add(10));
    println!("checked ok: {:?}", small.checked_add(5));
    println!("wrapping:   {}", small.wrapping_add(10));
    println!("saturating: {}", small.saturating_add(10));
    println!("overflowing: {:?}", small.overflowing_add(10));

    println!("7 / 2 = {}, -7 / 2 = {}, 7 % 3 = {}", 7 / 2, -7 / 2, 7 % 3);
    println!("literals: {} {} {} {}", 1_000_000, 0xff, 0o17, 0b1010);

    let wide: i64 = i64::from(small);
    let narrowed = 300i32 as u8;
    println!("widened: {wide}, 300 as u8: {narrowed}");
    println!("u8::try_from(300): {:?}", u8::try_from(300i32).is_err());
    println!("3.99 as i32: {}", 3.99_f64 as i32);
}
