## Learning objectives

Confirm your mastery of portable path handling, `IDisposable` stream management, lazy file iteration, and `System.Text.Json` configuration.

## Instructions

Answer each question before checking the explanation, paying special attention to security around `Path.Combine` and performance differences between `ReadAllLines` and `ReadLines`.

## Questions

**Q1.** *(Multiple choice (one answer))* Which method lazily streams a large text file one line at a time without loading the entire file into memory?

- A. File.ReadAllText
- B. File.ReadAllLines
- C. File.ReadLines
- D. File.OpenRead

**Q2.** *(True or false)* `Path.Combine("/srv/uploads", "/etc/passwd")` always returns a path inside `/srv/uploads`.

- True
- False

**Q3.** *(Short answer)* Why should `JsonSerializerOptions` be stored in a `static readonly` field instead of instantiated in a tight loop?

**Q4.** *(Find the bug)* A program writes rows with `new StreamWriter(path)` and immediately reads the file, finding 0 bytes on disk. Why?

**Q5.** *(Multiple choice (one answer))* How do you serialize C# enum values as readable strings (`"Active"`) instead of integers (`0`) in `System.Text.Json`?

- A. Set EnumHandling = Strings
- B. Add JsonStringEnumConverter to options.Converters
- C. Set WriteIndented = true
- D. Use ToString() in the constructor

---

## Answer key

Try every question before reading this part.

**Q1.** C (File.ReadLines)  
`File.ReadLines` returns an `IEnumerable<string>` that reads line-by-line on demand, unlike `ReadAllLines` (`string[]`) or `ReadAllText` (`string`).

**Q2.** False  
If the second argument is rooted (`/etc/passwd`), `Path.Combine` ignores earlier arguments and returns `/etc/passwd`! Always validate with `Path.GetFullPath`.

**Q3.** Each `JsonSerializerOptions` caches reflection/serialization metadata; creating a new instance per call destroys that cache and degrades throughput.  
This is explicitly recommended in official .NET performance guidance.

**Q4.** The `StreamWriter` was not disposed or flushed (missing `using`), so output remained in its internal buffer and the file handle stayed open.  
Wrap `StreamWriter` in a `using` block or `using var` declaration.

**Q5.** B (Add JsonStringEnumConverter to options.Converters)  
Add `new JsonStringEnumConverter()` to `options.Converters` (or apply `[JsonConverter(typeof(JsonStringEnumConverter))]`).
