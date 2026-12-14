fn main() {
    let pointer_bits = std::mem::size_of::<usize>() * 8;
    println!("Rust is installed and working.");
    println!("usize is {} bits wide on this target.", pointer_bits);
    println!("An i32 takes {} bytes.", std::mem::size_of::<i32>());
    println!("A char takes {} bytes.", std::mem::size_of::<char>());
}
