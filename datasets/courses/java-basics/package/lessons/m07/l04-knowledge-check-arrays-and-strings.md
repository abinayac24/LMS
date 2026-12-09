## Knowledge check

1. What is the index of the first element of an array?
2. What is `args.length` for an array with five elements?
3. What exception occurs when you use an index outside an array?
4. What is the default value of each element in `new int[3]`?
5. Does `text.toUpperCase()` change `text`?
6. What does `"Java".substring(1, 3)` return?
7. What does `indexOf` return when the text is not found?
8. Why use `StringBuilder` in a loop?

## Answer key

1. `0`.
2. `5` (and the last valid index is 4).
3. `ArrayIndexOutOfBoundsException`.
4. `0`.
5. No. Strings are immutable; the method returns a new string.
6. `"av"` (characters at index 1 and 2).
7. `-1`.
8. It changes one object instead of creating many temporary strings.
