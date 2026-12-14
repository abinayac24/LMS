## Questions

1. Which loop always runs its body at least once?
2. What are the three parts in a `for` header?
3. What is the difference between `break` and `continue`?
4. How many times does the inner body run in two nested loops of 3 and 4 passes?
5. Why start a "maximum" search with the first element rather than 0?
6. What is an off-by-one error? Give an example.

## Answers

1. `do-while`.
2. The initialisation, the condition and the update.
3. `break` ends the loop; `continue` skips to the next pass.
4. 12 times.
5. If all values are negative, 0 would wrongly stay as the maximum.
6. Running one pass too many or too few, for example `i <= n` instead of `i < n` when walking `n` elements, which touches one element past the end.
