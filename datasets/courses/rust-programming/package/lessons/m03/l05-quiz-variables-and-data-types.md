## Learning objectives

- Check your understanding of bindings, mutability, scalar and compound types and conversions.

## Questions

**Q1.** *(Multiple choice (one answer))* What is the type of `let n = 7;` when nothing else constrains it?

- A. u8
- B. i32
- C. i64
- D. usize

**Q2.** *(Predict the output)* What does this print?

```rust
fn main() {
    let x = 5;
    let x = x * 2;
    {
        let x = x + 1;
        print!("{x} ");
    }
    println!("{x}");
}
```

**Q3.** *(True or false)* Shadowing lets a name refer to a value of a different type.

- True
- False

**Q4.** *(Multiple choice (one answer))* What is `200u8.checked_add(100)`?

- A. 44
- B. 255
- C. None
- D. a panic

**Q5.** *(Fill in the blank)* Constants must have an explicit ____ annotation, e.g. `const LIMIT: u32 = 10;`.

**Q6.** *(Find the bug)* Why does this not compile?

```rust
fn main() {
    let items = [3, 4, 5];
    let i: i32 = 1;
    println!("{}", items[i]);
}
```

**Q7.** *(Multiple choice (several answers))* Which statements about `char` are true?

- A. It is written with single quotes
- B. It always takes 1 byte
- C. It can hold any Unicode scalar value
- D. `'ab'` is a valid char

**Q8.** *(Predict the output)* What does `println!("{}", 300i32 as u8);` print?

**Q9.** *(Short answer)* Why should money not be stored as `f64`?

**Q10.** *(Multiple choice (one answer))* What happens when a debug build evaluates `let x: u8 = 255; let y = x + 1;` with x not known until run time?

- A. y is 0
- B. y is 256
- C. the program panics with an overflow error
- D. y is 255

---

## Answer key

Try every question before reading this part.

**Q1.** B (i32)  
Integer literals default to i32.

**Q2.** 11 10  
The inner shadow (11) ends at the block; the outer x is 10.

**Q3.** True  
Each let creates a new variable, so the type may differ. A mut variable keeps its type.

**Q4.** C (None)  
300 does not fit in u8, so checked_add returns None.

**Q5.** type  
Unlike let, const never infers its type.

**Q6.** Array indexes must be usize; i is an i32.  
Declare `let i: usize = 1;` or convert with `items[i as usize]` after checking i is not negative.

**Q7.** A (It is written with single quotes), C (It can hold any Unicode scalar value)  
char is 4 bytes and holds exactly one Unicode scalar value.

**Q8.** 44  
as truncates to the low 8 bits: 300 - 256 = 44.

**Q9.** Binary floating point cannot represent most decimal fractions exactly, so sums drift (0.1 + 0.2 != 0.3); store integer cents instead.  
Integer arithmetic on the smallest currency unit is exact.

**Q10.** C (the program panics with an overflow error)  
Debug builds check for overflow and panic; release builds wrap unless checks are enabled.
