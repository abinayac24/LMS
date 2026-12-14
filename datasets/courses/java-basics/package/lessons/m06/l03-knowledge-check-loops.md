## Knowledge check

1. Which loop always runs its body at least once?
2. How many times does `for (int i = 0; i < 5; i++)` repeat?
3. What does `continue` do?
4. What does `break` do?
5. What is wrong with `while (true) { }` with no `break`?
6. After `for (int i = 1; i <= 3; i++) { }` has finished, what would `i` be if it were still visible?
7. How many `*` characters does a nested loop print if the outer loop runs 3 times and the inner loop 4 times?

## Answer key

1. `do-while`.
2. 5 times (i = 0, 1, 2, 3, 4).
3. It skips the rest of the current pass and starts the next one.
4. It ends the loop immediately.
5. It is an infinite loop: nothing ever stops it.
6. `4` (the loop ends when the condition `i <= 3` becomes false). The variable `i` is only visible inside the loop, so you cannot actually read it afterwards.
7. 12 (3 x 4).
