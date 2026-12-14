fn main() {
    let prices: [u64; 3] = [1999, 250, 1];
    let mut subtotal = 0;
    for p in prices {
        subtotal += p;
    }
    let tax = (subtotal * 8 + 50) / 100;
    let total = subtotal + tax;
    println!("subtotal {}.{:02} EUR", subtotal / 100, subtotal % 100);
    println!("tax      {}.{:02} EUR", tax / 100, tax % 100);
    println!("total    {}.{:02} EUR", total / 100, total % 100);
}
