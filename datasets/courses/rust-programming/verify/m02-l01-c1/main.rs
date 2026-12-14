fn main() {
    if cfg!(debug_assertions) {
        println!("This is a debug build: overflow checks are on.");
    } else {
        println!("This is a release build: optimised for speed.");
    }
    let os = std::env::consts::OS;
    let family = std::env::consts::FAMILY;
    println!("Compiled for the {family} family ({} characters in the OS name).", os.len());
}
