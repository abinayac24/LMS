fn main() {
    let (a, qa, pa) = ("Pencil", 3, 0.45);
    let (b, qb, pb) = ("Notebook", 2, 2.99);
    let (c, qc, pc) = ("Eraser", 1, 0.8);

    let ta = qa as f64 * pa;
    let tb = qb as f64 * pb;
    let tc = qc as f64 * pc;

    println!("{:<10}{:>3}{:>8.2}", a, qa, ta);
    println!("{:<10}{:>3}{:>8.2}", b, qb, tb);
    println!("{:<10}{:>3}{:>8.2}", c, qc, tc);
    println!("{}", "-".repeat(21));
    println!("{:<13}{:>8.2}", "TOTAL", ta + tb + tc);
}
