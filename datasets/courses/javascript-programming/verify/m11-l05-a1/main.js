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
