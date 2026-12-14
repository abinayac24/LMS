## Learning objectives

- Write a complete program that combines variables, arithmetic and formatted output.
- Produce output that matches a specification character for character.

## Assignment: Course banner and timetable

Write a program that prints a boxed banner for this course followed by a small timetable of the first four modules with their planned hours and the total. The output must match the reference exactly.

### Requirements

1. Store the course code, title and the four module names and hours in variables (no hard-coded totals).
2. Print a box 40 characters wide made of `+`, `-` and `|`, with the course code and title centred inside.
3. Print one line per module: module number right-aligned in 2, name left-aligned in 28, hours right-aligned in 6 with one decimal.
4. Print the total hours computed by the program, aligned with the hours column.
5. The program must compile without warnings.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Program compiles and runs without warnings | 20 |
| Banner box correct and centred | 25 |
| Timetable columns aligned as specified | 25 |
| Total computed, not hard-coded | 15 |
| Readable code: meaningful names, consistent formatting | 15 |

### Hints

- `"-".repeat(38)` builds the horizontal edge.
- `{:^38}` centres text inside the box.
- Keep the hours as `f64` so you can print `{:>6.1}`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Course banner

```rust
fn main() {
    let code = "RUST-101";
    let title = "Rust Programming";
    let (m1, h1) = ("Getting Started", 3.0);
    let (m2, h2) = ("Cargo and the Toolchain", 3.5);
    let (m3, h3) = ("Variables and Data Types", 4.0);
    let (m4, h4) = ("Functions and Control Flow", 4.5);

    let edge = format!("+{}+", "-".repeat(38));
    println!("{edge}");
    println!("|{:^38}|", code);
    println!("|{:^38}|", title);
    println!("{edge}");

    println!("{:>2} {:<28}{:>6.1}", 1, m1, h1);
    println!("{:>2} {:<28}{:>6.1}", 2, m2, h2);
    println!("{:>2} {:<28}{:>6.1}", 3, m3, h3);
    println!("{:>2} {:<28}{:>6.1}", 4, m4, h4);
    println!("{:>31}{:>6.1}", "Total", h1 + h2 + h3 + h4);
}
```

Expected output:

```text
+--------------------------------------+
|               RUST-101               |
|           Rust Programming           |
+--------------------------------------+
 1 Getting Started                3.0
 2 Cargo and the Toolchain        3.5
 3 Variables and Data Types       4.0
 4 Functions and Control Flow     4.5
                          Total  15.0
```

- The edge is `+` followed by 38 dashes and `+`: 40 characters in total.
- `{:^38}` centres each text inside the 38 characters between the `|` borders.
- Each module line is 2 + 1 + 28 + 6 = 37 characters wide. The total line right-aligns `Total` in 31 characters
  (the width of the number and name columns) so the hours column of the total lines up with the module hours.
