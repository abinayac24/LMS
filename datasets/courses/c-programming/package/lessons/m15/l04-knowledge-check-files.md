## Questions

1. What does `fopen` return when it fails?
2. What is the difference between modes `"w"` and `"a"`?
3. Why should you not use `while (!feof(f))` as the loop condition?
4. What do `fwrite` and `fread` return?
5. Why can a binary file written by one program fail to load in another?
6. Why does `fgetc` return an `int`?

## Answers

1. `NULL`.
2. `"w"` erases an existing file (or creates it); `"a"` keeps the contents and adds to the end.
3. `feof` is only true after a read has already failed, so the loop runs once too often. Test the return value of the read function.
4. The number of items transferred, which is less than requested on error or end of file.
5. Padding, type sizes and byte order can differ between compilers and systems.
6. So that `EOF` (a negative value) cannot be confused with any valid character value.
