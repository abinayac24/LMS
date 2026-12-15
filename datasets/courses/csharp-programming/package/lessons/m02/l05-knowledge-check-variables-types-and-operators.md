## Learning objectives

- Check your understanding of types, conversions, nullable values and operators.

Answer every question, then compare with the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* Which type should store a bank account balance?

- A. float
- B. double
- C. decimal
- D. long

**Q2.** *(Predict the output)* What does this print?

```csharp
Console.WriteLine(7 / 2);
Console.WriteLine(7 % 2);
Console.WriteLine(7 / 2.0);
```

**Q3.** *(True or false)* `var x = 5;` declares a variable that can later hold a string.

- True
- False

**Q4.** *(Multiple choice (one answer))* What is the value of `(int)-3.8`?

- A. -4
- B. -3
- C. 3
- D. -3.8

**Q5.** *(Fill in the blank)* To give a nullable `int? n` a value of 0 when it is null, write `int value = n ___ 0;`.

**Q6.** *(Multiple choice (several answers))* Which lines compile?

- A. decimal p = 9.99;
- B. long big = 5;
- C. int i = 3.0;
- D. double d = 10;

**Q7.** *(Predict the output)* What does this print?

```csharp
Console.WriteLine("Sum: " + 2 + 3);
Console.WriteLine(2 + 3 + " is the sum");
```

**Q8.** *(Find the bug)* The input is "abc". What goes wrong and how do you fix it?

```csharp
string? text = Console.ReadLine();
int age = int.Parse(text);
```

**Q9.** *(Multiple choice (one answer))* What does `Math.Round(4.5)` return?

- A. 4
- B. 5
- C. 4.5
- D. It throws

**Q10.** *(Short answer)* Explain the difference between `i++` and `++i` when used inside an expression.

---

## Answer key

Try every question before reading this part.

**Q1.** C (decimal)  
`decimal` stores decimal fractions exactly, which is what money needs. `double` and `float` introduce binary rounding errors; `long` cannot hold cents unless you scale manually.

**Q2.** 3, then 1, then 3.5 (one per line)  
Two ints give integer division (3) and remainder (1); with a double operand the division is fractional.

**Q3.** False  
`var` infers the type `int` once; the variable stays an `int`.

**Q4.** B (-3)  
A cast truncates toward zero, so the fraction is simply discarded.

**Q5.** ??  
The null-coalescing operator returns its left operand unless it is null.

**Q6.** B (long big = 5;), D (double d = 10;)  
int to long and int to double are implicit. 9.99 is a double and needs the m suffix for decimal; 3.0 is a double and needs a cast to int.

**Q7.** Sum: 23, then 5 is the sum  
Left to right: in the first line text + 2 gives text, then + 3 appends. In the second, 2 + 3 is computed as numbers first.

**Q8.** int.Parse throws a FormatException for invalid text. Use `if (int.TryParse(text, out int age)) ... else ...`.  
TryParse reports failure through its bool result instead of an exception, which suits user input.

**Q9.** A (4)  
The default is banker's rounding (to even): 4.5 rounds to 4.

**Q10.** `i++` yields the old value and then increments; `++i` increments first and yields the new value.  
Both add 1 to i; only the value of the expression differs.
