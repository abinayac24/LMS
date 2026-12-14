## Learning objectives

- Check your understanding of `ifstream`/`ofstream`, stream loop idioms, binary mode, and `std::filesystem`.

## Questions

**Q1.** *(Multiple choice (one answer))* What is the correct idiom to read every line of a `std::ifstream in`?

- A. while (!in.eof()) { std::getline(in, line); }
- B. while (std::getline(in, line))
- C. for (int i = 0; !in.fail(); ++i)
- D. while (in.good())

**Q2.** *(Multiple choice (one answer))* Which open mode appends to an existing file instead of truncating it?

- A. std::ios::in
- B. std::ios::trunc
- C. std::ios::app
- D. std::ios::binary

**Q3.** *(True or false)* A `std::ofstream` closes automatically when it leaves scope, even if an exception is thrown.

- True
- False

**Q4.** *(Fill in the blank)* Which C++17 namespace provides portable `path`, `exists`, and `file_size` operations?

**Q5.** *(Short answer)* Why does `std::setw(10)` behave differently from `std::fixed` or `std::setprecision(2)`?

**Q6.** *(True or false)* Writing a struct containing a `std::string` directly to a binary file with `out.write(reinterpret_cast<char*>(&obj), sizeof(obj))` safely saves the string's text.

- True
- False

**Q7.** *(Multiple choice (one answer))* Which stream class parses tokens from an in-memory `std::string` line by line?

- A. std::ofstream
- B. std::istringstream
- C. std::filesystem::path
- D. std::fstream

---

## Answer key

Try every question before reading this part.

**Q1.** B (while (std::getline(in, line)))  
Putting `std::getline(in, line)` inside the `while` condition checks whether the read itself succeeded.

**Q2.** C (std::ios::app)  
`std::ios::app` seeks to the end before every write instead of erasing existing content.

**Q3.** True  
File streams follow RAII and close the underlying OS file handle in their destructor.

**Q4.** std::filesystem  
`<filesystem>` provides `std::filesystem` (commonly aliased `namespace fs = std::filesystem;`).

**Q5.** `std::setw` only applies to the immediately following stream insertion, whereas `std::fixed` and `std::setprecision` persist until changed.  
Always place `std::setw` right before each padded value.

**Q6.** False  
`std::string` contains internal pointers/metadata rather than fixed inline characters for arbitrary lengths; serialize its length and `.data()` characters explicitly instead.

**Q7.** B (std::istringstream)  
`std::istringstream` wraps a `std::string` as an input stream.
