## Learning objectives

- combine custom error subclasses, defensive parsing, `finally` telemetry, and error `cause` reporting,
- isolate malformed records without losing valid data,
- produce a structured import audit report.

## Design notes and edge cases

Write an importer `importCsvUsers(csvText)` that validates header presence (`id,name,email,age`), tracks a `duration` or `cleanupDone` flag in `finally`, throws `CsvFormatError` if the header itself is missing/invalid, and Collect per-line `RowValidationError` objects for bad rows (`age` not integer `13..120`, invalid email, wrong column count) while importing every valid row cleanly and preserving the exact 1-based line numbers for diagnostics.

## Assignment: Resilient CSV record importer

Build `CsvFormatError` and `RowValidationError` subclasses and an importer that rejects corrupt headers fatally while collecting row-level errors cleanly.

### Requirements

1. Define `CsvFormatError extends Error` (header/structure failures) and `RowValidationError extends Error` (carries `line` and `field`).
2. Verify header equals `id,name,email,age`; otherwise throw `CsvFormatError`.
3. Validate each row: 4 fields, non-empty `name`, email containing `@` and `.`, and integer `age` in `13..120`.
4. Use `try/finally` around the import run to guarantee an `audit.closed = true` cleanup flag is set even on fatal header error.
5. Return `{ imported, errors, audit }` and test both a mixed valid/invalid batch and a fatal bad-header batch.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Custom Error hierarchy with fields | 25 |
| Fatal header validation vs row isolation | 30 |
| finally cleanup guarantee | 15 |
| Accurate age/email/column checks | 20 |
| Clean test output | 10 |

### Hints

- Trim lines and skip empty trailing lines before validating column count.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: CSV importer reference solution

```js
class CsvFormatError extends Error {
  constructor(msg) { super(msg); this.name = "CsvFormatError"; }
}
class RowValidationError extends Error {
  constructor(line, field, msg) {
    super(msg);
    this.name = "RowValidationError";
    this.line = line;
    this.field = field;
  }
}

function importCsvUsers(csvText) {
  const audit = { started: true, closed: false, totalLines: 0 };
  const imported = [];
  const errors = [];
  try {
    const lines = csvText.trim().split(/\r?\n/);
    if (lines[0] !== "id,name,email,age") {
      throw new CsvFormatError(`Bad header: "${lines[0]}"`);
    }
    for (let i = 1; i < lines.length; i++) {
      const raw = lines[i].trim();
      if (!raw) continue;
      audit.totalLines++;
      try {
        const parts = raw.split(",");
        if (parts.length !== 4) throw new RowValidationError(i + 1, "row", "expected 4 columns");
        const [id, name, email, ageStr] = parts.map((s) => s.trim());
        if (!name) throw new RowValidationError(i + 1, "name", "empty name");
        if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) throw new RowValidationError(i + 1, "email", "invalid email");
        const age = Number(ageStr);
        if (!Number.isInteger(age) || age < 13 || age > 120) throw new RowValidationError(i + 1, "age", "age out of 13..120");
        imported.push({ id, name, email, age });
      } catch (err) {
        if (err instanceof RowValidationError) {
          errors.push({ line: err.line, field: err.field, message: err.message });
        } else {
          throw err;
        }
      }
    }
    return { imported, errors, audit };
  } finally {
    audit.closed = true;
  }
}

const sample = `id,name,email,age
1,Asha,asha@test.com,24
2,,bad-email,20
3,Bilal,bilal@test.com,9
4,Cara,cara@test.com,31`;

console.log("Batch 1:", importCsvUsers(sample));

try {
  importCsvUsers("wrong,header\n1,a,b,20");
} catch (err) {
  console.log("Batch 2 fatal:", err.name, err.message);
}
```

Expected output:

```text
Batch 1: {
  imported: [
    { id: '1', name: 'Asha', email: 'asha@test.com', age: 24 },
    { id: '4', name: 'Cara', email: 'cara@test.com', age: 31 }
  ],
  errors: [
    { line: 3, field: 'name', message: 'empty name' },
    { line: 4, field: 'age', message: 'age out of 13..120' }
  ],
  audit: { started: true, closed: true, totalLines: 4 }
}
Batch 2 fatal: CsvFormatError Bad header: "wrong,header"
```

- Row 2 fails on empty name (`line 3`), row 3 fails on age `9` (`line 4`), while Asha and Cara import cleanly.
- Batch 2 throws `CsvFormatError` immediately on the bad header.
