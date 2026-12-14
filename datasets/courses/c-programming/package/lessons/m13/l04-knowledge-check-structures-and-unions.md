## Questions

1. What is the difference between `.` and `->`?
2. Why can `sizeof(struct S)` be larger than the sum of its members?
3. Can you compare two structures with `==`?
4. What does a union do with its members' memory?
5. What does the "tag" in a tagged union do?
6. What value does the first enumerator get by default?

## Answers

1. `.` accesses a member of a structure value; `->` accesses a member through a pointer to a structure.
2. The compiler may add padding between members for alignment.
3. No. Compare member by member.
4. All members share the same memory, so only one holds a valid value at a time.
5. It records which member is currently valid.
6. 0.
