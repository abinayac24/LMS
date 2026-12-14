struct Lcg {
    state: u64,
}

impl Lcg {
    fn new(seed: u64) -> Lcg {
        Lcg { state: seed }
    }

    fn next(&mut self) -> u64 {
        self.state = self.state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        self.state >> 33
    }

    fn roll(&mut self) -> u64 {
        self.next() % 6 + 1
    }
}

fn main() {
    let mut a = Lcg::new(42);
    let mut b = Lcg::new(42);
    let first: Vec<u64> = (0..5).map(|_| a.roll()).collect();
    let second: Vec<u64> = (0..5).map(|_| b.roll()).collect();
    println!("Same seed gives the same rolls: {}", first == second);
    println!("All rolls between 1 and 6: {}", first.iter().all(|r| (1..=6).contains(r)));
}
