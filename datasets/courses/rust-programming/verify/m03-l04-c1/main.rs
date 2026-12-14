const SECS_PER_MIN: u64 = 60;
const SECS_PER_HOUR: u64 = 60 * SECS_PER_MIN;
const SECS_PER_DAY: u64 = 24 * SECS_PER_HOUR;

fn main() {
    let total: u64 = 98_765;
    let days = total / SECS_PER_DAY;
    let hours = total % SECS_PER_DAY / SECS_PER_HOUR;
    let minutes = total % SECS_PER_HOUR / SECS_PER_MIN;
    let seconds = total % SECS_PER_MIN;
    println!("{total} s = {days} d {hours:02}:{minutes:02}:{seconds:02}");
}
