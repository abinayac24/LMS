fn main() {
    let a = 0.1 + 0.2;
    println!("0.1 + 0.2 = {a}");
    println!("equal to 0.3? {}", a == 0.3);
    println!("close to 0.3? {}", (a - 0.3).abs() < 1e-12);

    let radius = 2.0_f64;
    let area = std::f64::consts::PI * radius.powi(2);
    println!("area = {:.3}, sqrt(2) = {:.4}", area, 2.0_f64.sqrt());
    println!("rounding 2.5: round={} floor={} ceil={}", 2.5_f64.round(), 2.5_f64.floor(), 2.5_f64.ceil());
    println!("1.0 / 0.0 = {}", 1.0_f64 / 0.0);

    let logged_in = true;
    let is_admin = false;
    println!("can edit: {}", logged_in && is_admin);
    println!("can view: {}", logged_in || is_admin);

    let letters = ['R', 'u', '7', ' ', 'é'];
    for c in letters {
        println!("{:?}: alphabetic={} numeric={} upper={}", c, c.is_alphabetic(), c.is_numeric(), c.to_uppercase());
    }
    println!("digit value of '7': {:?}", '7'.to_digit(10));
}
