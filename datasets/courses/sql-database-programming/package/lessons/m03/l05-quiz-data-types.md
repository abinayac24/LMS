## Learning objectives

- Check your understanding of PostgreSQL data types.

## Questions

**Q1.** *(Multiple choice (one answer))* Which type should store product prices?

- A. real
- B. double precision
- C. numeric(10,2)
- D. text

**Q2.** *(Predict the output)* What does this print?

```sql
SELECT DATE '2026-03-10' - DATE '2026-03-01' AS d;
```

**Q3.** *(True or false)* Changing the session TimeZone changes the values stored in a timestamptz column.

- True
- False

**Q4.** *(Multiple choice (several answers))* Which values should normally be stored as text? (choose all)

- A. Phone number
- B. Quantity ordered
- C. Postcode
- D. ISBN
- E. Salary

**Q5.** *(Fill in the blank)* The PostgreSQL shorthand for CAST('5' AS integer) is `'5'____`.

**Q6.** *(Predict the output)* What is the value of r?

```sql
SELECT '2.5'::numeric::integer AS r;
```

**Q7.** *(Multiple choice (one answer))* What does `meta ->> 'name'` return?

- A. jsonb
- B. text
- C. boolean
- D. an array

**Q8.** *(Find the bug)* This query should find logins on 15 March 2026 but returns almost nothing. Why?

```sql
SELECT * FROM logins WHERE at = '2026-03-15';
```

**Q9.** *(Short answer)* When is a separate table better than an array column?

---

## Answer key

Try every question before reading this part.

**Q1.** C (numeric(10,2))  
numeric is exact; floating-point types introduce rounding errors.

**Q2.** 9  
Subtracting two dates gives the number of days as an integer.

**Q3.** False  
timestamptz stores an absolute moment (UTC internally); the time zone only affects display.

**Q4.** A (Phone number), C (Postcode), D (ISBN)  
Identifiers that may contain leading zeros, spaces or letters are text; quantities and money are numbers.

**Q5.** ::integer  
The double-colon operator casts a value to a type.

**Q6.** 3  
Casting numeric to integer rounds half away from zero.

**Q7.** B (text)  
->> extracts a value as text; -> extracts it as jsonb.

**Q8.** at is a timestamp; the literal becomes midnight, so only logins exactly at 00:00 match. Use at >= '2026-03-15' AND at < '2026-03-16'.  
Comparing a timestamp with a date literal compares with the start of that day.

**Q9.** When the elements must be constrained by foreign keys, queried, joined, counted or updated individually.  
Arrays cannot have foreign keys on their elements and are awkward to join; a related table is normalised.
