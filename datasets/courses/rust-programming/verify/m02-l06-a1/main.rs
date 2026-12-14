const KM_PER_MILE: f64 = 1.609344;
const LB_PER_KG: f64 = 2.20462262;

fn c_to_f(c: f64) -> f64 { c * 9.0 / 5.0 + 32.0 }
fn f_to_c(f: f64) -> f64 { (f - 32.0) * 5.0 / 9.0 }
fn km_to_miles(km: f64) -> f64 { km / KM_PER_MILE }
fn miles_to_km(mi: f64) -> f64 { mi * KM_PER_MILE }
fn kg_to_lb(kg: f64) -> f64 { kg * LB_PER_KG }
fn lb_to_kg(lb: f64) -> f64 { lb / LB_PER_KG }

fn close(a: f64, b: f64) -> bool {
    (a - b).abs() < 1e-9
}

fn run_checks() -> usize {
    let checks = [
        close(c_to_f(100.0), 212.0),
        close(c_to_f(-40.0), -40.0),
        close(f_to_c(32.0), 0.0),
        close(f_to_c(c_to_f(21.5)), 21.5),
        close(miles_to_km(1.0), 1.609344),
        close(km_to_miles(miles_to_km(26.2)), 26.2),
        close(km_to_miles(0.0), 0.0),
        close(kg_to_lb(1.0), 2.20462262),
        close(lb_to_kg(kg_to_lb(70.0)), 70.0),
        close(lb_to_kg(0.0), 0.0),
        close(miles_to_km(km_to_miles(5.0)), 5.0),
        close(c_to_f(f_to_c(98.6)), 98.6),
    ];
    for (i, ok) in checks.iter().enumerate() {
        assert!(*ok, "check {} failed", i + 1);
    }
    checks.len()
}

fn main() {
    let passed = run_checks();
    println!("{passed} checks passed");
    println!("{:>6} {:>8} {:>8} {:>8} {:>8} {:>8} {:>8}", "x", "C->F", "F->C", "km->mi", "mi->km", "kg->lb", "lb->kg");
    for x in [0.0, 10.0, 25.0, 100.0] {
        println!("{:>6.2} {:>8.2} {:>8.2} {:>8.2} {:>8.2} {:>8.2} {:>8.2}",
                 x, c_to_f(x), f_to_c(x), km_to_miles(x), miles_to_km(x), kg_to_lb(x), lb_to_kg(x));
    }
}
