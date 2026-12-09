## Multiple choice

**Q1.** Which mode opens a file for writing and erases any existing content?

- A. `"r"`
- B. `"a"`
- C. `"w"`
- D. `"x"`

**Q2.** Why do we use `with open(...)`?

- A. it makes the file read-only
- B. it closes the file automatically, even if an error occurs
- C. it is faster than `open`
- D. it creates a backup

**Q3.** What exception is raised when you open a file that does not exist for reading?

- A. `ValueError`
- B. `FileNotFoundError`
- C. `KeyError`
- D. `EOFError`

**Q4.** Which expression joins a folder and file name using `pathlib`?

- A. `Path("data") + "file.txt"`
- B. `Path("data") / "file.txt"`
- C. `Path("data").join("file.txt")`
- D. `Path("data", "+", "file.txt")`

**Q5.** What does `json.dumps({"a": 1})` return?

- A. a dictionary
- B. a file object
- C. a string of JSON text
- D. `None`

**Q6.** Which mode adds new text to the end of an existing file?

- A. `"w"`
- B. `"a"`
- C. `"r+"`
- D. `"x"`

## True or false

**Q7.** `file.write("hello")` automatically adds a newline. (True / False)

**Q8.** Values read from a CSV file are strings, even if they look like numbers. (True / False)

## Short answer

**Q9.** Write the code to print every line of `data.txt` without the trailing newline.

**Q10.** Why is it recommended to pass `encoding="utf-8"` when opening a text file?

## Answer key

1. **C.** `"w"` truncates (erases) an existing file.
2. **B.** `with` closes the file for you.
3. **B.** `FileNotFoundError`.
4. **B.** The `/` operator joins path parts.
5. **C.** `dumps` returns a string.
6. **B.** `"a"` appends.
7. **False.** You must add `\n` yourself.
8. **True.** Convert them with `int()` or `float()`.
9. ```python
   with open("data.txt", encoding="utf-8") as file:
       for line in file:
           print(line.strip())
   ```
10. Without it the default encoding depends on the operating system, so the same program could
    read or write different bytes on different computers.
