## Learning objectives

- Check your understanding of file handling, CSV parsing and JSON decoding.
- Explain which tool to use for small files, large files and untrusted data.

## Questions

**Q1.** *(Multiple choice (one answer))* Which approach keeps memory use constant for a 5 GB log file?

- A. file_get_contents
- B. file()
- C. fopen with fgets in a loop
- D. json_decode

**Q2.** *(True or false)* `json_decode('{bad')` throws an exception by default.

- True
- False

**Q3.** *(Multiple choice (one answer))* What does `fopen($p, 'w')` do to an existing file?

- A. Appends to it
- B. Truncates it
- C. Fails if it exists
- D. Opens it read-only

**Q4.** *(Multiple choice (several answers))* Which are good defences against directory traversal?

- A. realpath + prefix check
- B. str_replace('../', '', $name)
- C. An allow list of file names
- D. Checking the file extension

**Q5.** *(Fill in the blank)* To make `json_decode` return associative arrays pass `___` as the second argument.

**Q6.** *(Find the bug)* A CSV importer uses `explode(',', $line)` and breaks on the value `"Lee, Ann"`. What is the fix?

**Q7.** *(Short answer)* Why prefix export cells that start with `=` with a quote?

**Q8.** *(Predict the output)* What does `echo json_encode([]);` print?

**Q9.** *(True or false)* Implementing `JsonSerializable` lets a class hide private fields from `json_encode`.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** C (fopen with fgets in a loop)  
Streaming with `fopen` and `fgets` holds one line at a time.

**Q2.** False  
Without `JSON_THROW_ON_ERROR` it silently returns `null`.

**Q3.** B (Truncates it)  
Mode `w` truncates the file to zero length.

**Q4.** A (realpath + prefix check), C (An allow list of file names)  
Resolving the real path and checking the prefix, or accepting only names from an allow list, both work. Removing `../` with `str_replace` can be bypassed (`....//`), and checking the extension does not restrict the folder.

**Q5.** true  
`json_decode($json, true)` returns arrays instead of `stdClass` objects.

**Q6.** Use `fgetcsv` (or `str_getcsv`), which understands quoted fields.  
Quoted commas are part of the value, which `explode` cannot know.

**Q7.** A spreadsheet would execute them as formulas (formula injection); the quote makes them plain text.  
Untrusted data in an export can attack the person opening it.

**Q8.** []  
An empty PHP array is always encoded as a JSON array; use `new stdClass()` for `{}`.

**Q9.** True  
`jsonSerialize()` returns exactly the data that should be encoded.
