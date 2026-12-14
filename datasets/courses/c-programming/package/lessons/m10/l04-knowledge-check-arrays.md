## Questions

1. What are the valid indices of `int a[8]`?
2. What does `int a[5] = {1, 2};` store in `a[3]`?
3. Why must you pass the length when passing an array to a function?
4. What happens when you write to `a[8]` in `int a[8]`?
5. Can you copy an array with `b = a;`?
6. Why does binary search need a sorted array?

## Answers

1. 0 to 7.
2. 0. Elements without an initialiser are set to zero when at least one is given.
3. The function receives only a pointer to the first element, so it cannot know the size.
4. Undefined behaviour: it overwrites memory outside the array. This is a buffer overflow.
5. No. Copy element by element or with `memcpy`.
6. Each step discards half the range by comparing with the middle, which is only valid when the data is in order.
