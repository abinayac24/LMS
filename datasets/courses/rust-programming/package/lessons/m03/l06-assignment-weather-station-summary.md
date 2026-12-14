## Learning objectives

- Combine arrays, tuples, numeric types and conversions in one program.
- Produce a clear, aligned report from raw data.

## Assignment: Weekly weather summary

A weather station records, for each of seven days, the minimum and maximum temperature (tenths of a degree as `i32`, to avoid floating point in storage) and the rainfall in millimetres (`u16`). Write a program that prints a daily table and a weekly summary.

### Requirements

1. Store the week as an array of seven tuples `(&str, i32, i32, u16)`: day name, min and max in tenths, rain.
2. Print each day with min, max and daily range converted to degrees with one decimal.
3. Compute the warmest day (highest max), the coldest night (lowest min), total rain and the number of dry days (0 mm).
4. Compute the average of the daily maxima as `f64` with two decimals.
5. Use no floating point until printing; no warnings.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Data modelled with an array of tuples | 15 |
| Correct daily table with conversions | 25 |
| Correct summary statistics | 30 |
| Integer-only storage and explicit conversions | 15 |
| Clean, readable code | 15 |

### Hints

- Convert tenths to degrees for printing with `f64::from(t) / 10.0`.
- Track the warmest day by storing its index or its name together with the value.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Weather station summary

```rust
fn deg(tenths: i32) -> f64 {
    f64::from(tenths) / 10.0
}

fn main() {
    let week: [(&str, i32, i32, u16); 7] = [
        ("Mon", 52, 141, 0),
        ("Tue", 61, 158, 3),
        ("Wed", 44, 120, 12),
        ("Thu", -8, 97, 0),
        ("Fri", 15, 133, 1),
        ("Sat", 70, 189, 0),
        ("Sun", 66, 175, 5),
    ];

    println!("{:<4}{:>7}{:>7}{:>7}{:>6}", "Day", "Min", "Max", "Range", "Rain");
    let mut warmest = week[0];
    let mut coldest = week[0];
    let mut rain_total: u32 = 0;
    let mut dry_days = 0;
    let mut max_sum = 0;
    for day in week {
        let (name, min, max, rain) = day;
        println!("{:<4}{:>7.1}{:>7.1}{:>7.1}{:>6}", name, deg(min), deg(max), deg(max - min), rain);
        if max > warmest.2 {
            warmest = day;
        }
        if min < coldest.1 {
            coldest = day;
        }
        rain_total += u32::from(rain);
        if rain == 0 {
            dry_days += 1;
        }
        max_sum += max;
    }
    println!();
    println!("Warmest day:  {} ({:.1})", warmest.0, deg(warmest.2));
    println!("Coldest night: {} ({:.1})", coldest.0, deg(coldest.1));
    println!("Total rain: {rain_total} mm, dry days: {dry_days}");
    println!("Average maximum: {:.2}", f64::from(max_sum) / 10.0 / week.len() as f64);
}
```

Expected output:

```text
Day     Min    Max  Range  Rain
Mon     5.2   14.1    8.9     0
Tue     6.1   15.8    9.7     3
Wed     4.4   12.0    7.6    12
Thu    -0.8    9.7   10.5     0
Fri     1.5   13.3   11.8     1
Sat     7.0   18.9   11.9     0
Sun     6.6   17.5   10.9     5

Warmest day:  Sat (18.9)
Coldest night: Thu (-0.8)
Total rain: 21 mm, dry days: 3
Average maximum: 14.47
```

- Temperatures stay integers (tenths) for all comparisons and sums; `deg` converts only for printing.
- Tuples are `Copy` here (they contain only copyable values), so `warmest = day` simply copies the tuple.
- Sum of maxima = 1013 tenths = 101.3 degrees; divided by 7 = 14.47.
- Rain: 0 + 3 + 12 + 0 + 1 + 0 + 5 = 21 mm; three dry days.
