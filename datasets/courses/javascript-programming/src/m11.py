from h import C, L, M, Q, S, links

L1 = L("Error Handling with try/catch/finally and Custom Errors", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- handle runtime errors cleanly using `try`, `catch`, and `finally` blocks,
- inspect built-in error types (`Error`, `TypeError`, `RangeError`, `SyntaxError`) and error `.cause` chains,
- create domain-specific `Error` subclasses with `name` and structured metadata,
- distinguish recoverable operational errors from programmer bugs.

## Throwing and catching cleanly

Always throw real `Error` instances (`throw new Error("...")`), never bare strings (`throw "oops"`). An `Error` captures a stack trace (`err.stack`) and standard `err.name` and `err.message` properties that logging tools and debuggers expect.

`finally` runs unconditionally whether the `try` block succeeded or threw an exception — ideal for releasing locks, closing files, or resetting loading spinners. In modern JavaScript (ES2022), `new Error("Failed to load user", { cause: originalErr })` wraps lower-level failures without losing the original stack trace!

## Custom error subclasses

```js
class ValidationError extends Error {
  constructor(field, message) {
    super(message);
    this.name = "ValidationError";
    this.field = field;
  }
}
```

Inside `catch (err)`, check `if (err instanceof ValidationError)` to return a 400 validation error while rethrowing unexpected system errors (`throw err;`).

## Real-world application and common mistakes

Backend services, parsers, and API clients attach error codes and `cause` chains so logs explain both *what* operation failed and *why*.

- Using an empty `catch (err) {}` block that silently hides failures and makes debugging impossible.
- Catching `err` and assuming it is always an `Error` object without checking `err instanceof Error`.
- Catching a broad error and returning `null` everywhere instead of distinguishing expected user input errors from unexpected bugs.
- Dropping the original exception when rethrowing (`throw new Error("failed")` without `{ cause: err }`), losing the underlying stack trace.
- Confusing expected user validation failures (such as a bad email address) with programmer bugs (such as dereferencing `undefined`), instead of handling the former gracefully and letting the latter fail loudly.
""", code=[
    C("Custom Error hierarchy, error cause and finally cleanup", r"""
class AppError extends Error {
  constructor(message, code, options) {
    super(message, options);
    this.name = this.constructor.name;
    this.code = code;
  }
}

class ValidationError extends AppError {
  constructor(field, message) {
    super(message, "VALIDATION_ERROR");
    this.field = field;
  }
}

function parsePort(raw) {
  let cleaned = false;
  try {
    const n = Number(raw);
    if (!Number.isInteger(n) || n < 1 || n > 65535) {
      throw new ValidationError("port", `Invalid port "${raw}"`);
    }
    return n;
  } finally {
    cleaned = true;
    void cleaned;
  }
}

for (const input of ["8080", "abc", "70000"]) {
  try {
    console.log("Port ok:", parsePort(input));
  } catch (err) {
    if (err instanceof ValidationError) {
      console.log(`${err.name} [${err.field}]: ${err.message}`);
    } else {
      throw err;
    }
  }
}
""", r"""
Port ok: 8080
ValidationError [port]: Invalid port "abc"
ValidationError [port]: Invalid port "70000"
""", r"""
- `this.name = this.constructor.name` automatically sets `"ValidationError"` on subclasses.
- Re-throwing unrecognized errors (`else { throw err; }`) prevents masking real bugs.
"""),
], links=links("trycatch", "error", "control"))

L2 = L("Debugging JavaScript in Node.js, DevTools and ESLint", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- apply a systematic debugging workflow: reproduce, narrow down, inspect state, fix, and add a regression check,
- use `console.table`, `console.time`, `debugger;` breakpoints, and Node `--inspect` / VS Code / Chrome DevTools,
- catch common bugs early using static analysis (`ESLint`) and consistent formatting (`Prettier`).

## Beyond `console.log`

While quick `console.log({ x, y })` prints (notice the `{ }` object shorthand that labels each variable automatically!) are handy, interactive debuggers let you pause on any line, step line-by-line, inspect the full call stack, and set **conditional breakpoints** (e.g., pause only when `i === 999` or `amount < 0`).

In Node.js:
- Insert `debugger;` or run `node --inspect-brk app.js`, then attach VS Code or open `chrome://inspect`.
- Use `console.table(rows)` to view arrays of objects cleanly, and `console.time("sort")` / `console.timeEnd("sort")` to measure hotspots.

## Real-world application and common mistakes

Professional teams wire **ESLint** (`eslint`) into CI and editors to catch unused variables, unreachable code, missing `await`s, and accidental `=` inside `if (a = b)` before code ever runs, while **Prettier** keeps formatting consistent across every contributor's editor. When debugging tricky state transitions, write down what you expect each variable to hold *before* stepping through the breakpoint — confirming or falsifying that prediction narrows the root cause in minutes instead of hours. Never debug by randomly editing five lines at once; change one assumption at a time and add a regression check once fixed. Keep stack traces readable by giving functions clear names rather than anonymous callbacks wherever possible, and inspect `err.stack` during debugging to pinpoint the exact failing call frame quickly without guessing.
""", code=[
    C("Structured debugging logs, assertions and defensive guards", r"""
function computeAverage(scores) {
  if (!Array.isArray(scores)) {
    throw new TypeError("scores must be an array");
  }
  if (scores.length === 0) return null;
  let sum = 0;
  for (const s of scores) {
    if (typeof s !== "number" || Number.isNaN(s)) {
      throw new RangeError(`Invalid score value: ${s}`);
    }
    sum += s;
  }
  return Number((sum / scores.length).toFixed(2));
}

const cohorts = [
  { name: "Cohort A", scores: [80, 90, 85] },
  { name: "Cohort B", scores: [] },
  { name: "Cohort C", scores: [70, "bad"] },
];

for (const c of cohorts) {
  try {
    console.log(c.name, "-> avg:", computeAverage(c.scores));
  } catch (err) {
    console.log(c.name, "-> error:", `${err.name}: ${err.message}`);
  }
}
""", r"""
Cohort A -> avg: 85
Cohort B -> avg: null
Cohort C -> error: RangeError: Invalid score value: bad
""", r"""
- Guarding preconditions at function boundaries turns silent `NaN` propagation into immediate, explicit `TypeError` / `RangeError` diagnostics.
"""),
], links=links("debugging", "nodedebug", "devtoolsjs", "eslint", "prettier"))

PRACTICE = L("Practice: Error Handling and Debugging", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- wrap low-level parse/IO failures with informative `cause` chains,
- design defensive validation helpers that return structured errors or throw typed exceptions,
- trace and fix subtle type, boundary, and mutation bugs.

## Exercise 1 (beginner): Safe JSON wrapper

Write `parseJsonSafe(text, fallback = null)` returning `{ ok: true, value }` on success or `{ ok: false, error: err.message, value: fallback }` on syntax error.

## Exercise 2 (intermediate): Error wrapping with `cause`

Write `loadUserConfig(jsonText)` that parses JSON, validates `port` (`1..65535`), and throws `new Error("Config load failed", { cause: err })` on failure so callers see both high-level context and root cause.

## Exercise 3 (intermediate): `finally` resource cleanup tracker

Simulate acquiring a lock (`lock.active = true`), running an action callback that may throw, and guaranteeing `lock.active = false` in `finally`.

## Exercise 4 (debugging): Silent NaN bug

```js
function discount(price, pct) {
  return price - price * (pct / 100);
}
console.log(discount("100", "20%")); // BUG: prints NaN!
```

`"20%" / 100` evaluates to `NaN`, silently poisoning downstream math. Validate `Number.isFinite(price) && Number.isFinite(pct)` at the start and throw `TypeError` on invalid inputs.

## Exercise 5 (advanced): Real-world scenario, batch record validator

Process an array of raw order objects, collecting valid orders and per-index `ValidationError` messages without letting one bad order abort the entire batch.

## Self-check challenge

Extend the batch validator to also reject orders missing a string `id` or having `qty > 1000`, and verify that an empty input array `[]` returns `{ valid: [], errors: [] }` cleanly without throwing. Verify also that `withLock` restores `lock.active = false` on both normal returns and thrown exceptions, and confirm `parseJsonSafe` returns the caller's custom `fallback` value when parsing malformed text.
""", code=[
    C("Solutions 1-5: safe JSON, cause chains, finally guard and batch validator", r"""
function parseJsonSafe(text, fallback = null) {
  try {
    return { ok: true, value: JSON.parse(text) };
  } catch (err) {
    return { ok: false, error: err.message, value: fallback };
  }
}
console.log("Ex1:", parseJsonSafe('{"a":1}'), parseJsonSafe("{bad}"));

function loadUserConfig(raw) {
  try {
    const cfg = JSON.parse(raw);
    if (!Number.isInteger(cfg.port) || cfg.port < 1 || cfg.port > 65535) {
      throw new RangeError("port out of range");
    }
    return cfg;
  } catch (err) {
    throw new Error("Config load failed", { cause: err });
  }
}
try {
  loadUserConfig('{"port":99999}');
} catch (err) {
  console.log("Ex2:", err.message, "-> cause:", err.cause.message);
}

const lock = { active: false };
function withLock(fn) {
  lock.active = true;
  try {
    return fn();
  } finally {
    lock.active = false;
  }
}
try {
  withLock(() => { throw new Error("boom"); });
} catch {}
console.log("Ex3 lock active after throw:", lock.active);

class OrderError extends Error {
  constructor(idx, msg) { super(msg); this.name = "OrderError"; this.idx = idx; }
}
const rawOrders = [
  { id: "O1", qty: 2, unitPrice: 15 },
  { id: "O2", qty: -1, unitPrice: 10 },
  { id: "O3", qty: 3, unitPrice: "bad" },
];
const valid = [], errors = [];
rawOrders.forEach((o, i) => {
  try {
    if (!Number.isInteger(o.qty) || o.qty <= 0) throw new OrderError(i, "qty must be positive integer");
    if (typeof o.unitPrice !== "number" || o.unitPrice < 0) throw new OrderError(i, "invalid unitPrice");
    valid.push({ id: o.id, total: o.qty * o.unitPrice });
  } catch (err) {
    errors.push(`row ${err.idx}: ${err.message}`);
  }
});
console.log("Ex5 valid:", valid, "errors:", errors);
""", r"""
Ex1: { ok: true, value: { a: 1 } } {
  ok: false,
  error: "Expected property name or '}' in JSON at position 1 (line 1 column 2)",
  value: null
}
Ex2: Config load failed -> cause: port out of range
Ex3 lock active after throw: false
Ex5 valid: [ { id: 'O1', total: 30 } ] errors: [ 'row 1: qty must be positive integer', 'row 2: invalid unitPrice' ]
""", r"""
- `finally` resets `lock.active = false` even though the callback threw `"boom"`.
- Batch processing isolates per-row `OrderError`s so valid orders still succeed.
"""),
])

QUIZ = L("Quiz: Error Handling and Debugging", 20, r"""
## Learning objectives

- check your understanding of `try/catch/finally`, custom `Error` classes, error `cause`, and debugging tools.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "When does a `finally` block execute?", 2,
      "`finally` always runs after `try` (and `catch` if an error occurred), even when `return` or `throw` happens inside `try`.",
      options=["Only when no error is thrown", "Only when catch runs", "Always, whether try succeeds or throws", "Only in async functions"]),
    Q("truefalse", "Throwing a plain string (`throw 'failed'`) preserves a JavaScript stack trace just like `throw new Error('failed')`.", False,
      "Only `Error` objects capture `.stack`, `.name`, and `.message` reliably."),
    Q("mcq", "Which ES2022 option attaches an underlying root error when rethrowing a higher-level `Error`?", 1,
      "`new Error('...', { cause: err })` preserves the original error on `.cause`.",
      options=["{ parent: err }", "{ cause: err }", "{ inner: err }", "{ source: err }"]),
    Q("fill", "Which global static-analysis tool catches unused variables and suspicious JavaScript patterns before execution?", "ESLint",
      "ESLint statically analyzes JavaScript source files against configurable rules."),
    Q("debug", "Why is an empty `catch (e) {}` block considered a serious anti-pattern?",
      "Swallowing errors silently hides bugs and corrupt state, making failures appear much later with no diagnostics.",
      "Always log, recover explicitly, or rethrow."),
    Q("output", "What does this print?", "`finally done` then `caught: fail`",
      "`finally` executes before the thrown error propagates to the outer `catch`.",
      code=r"""
try {
  try { throw new Error("fail"); }
  finally { console.log("finally done"); }
} catch (e) { console.log("caught:", e.message); }
"""),
    Q("short", "Why should functions validate external inputs at boundaries rather than letting `NaN` propagate silently?",
      "Because `NaN` spreads silently through arithmetic (`NaN + 5 === NaN`), hiding the original invalid input far from where the problem displays.",
      "Failing loudly at the boundary points straight to the bad input."),
    Q("mcq", "Which built-in error type is thrown automatically when `JSON.parse('{bad')` fails?", 2,
      "`JSON.parse` throws a `SyntaxError` on invalid JSON text.",
      options=["TypeError", "RangeError", "SyntaxError", "ReferenceError"]),
])

ASSIGN = L("Assignment: Resilient CSV Record Importer", 55, r"""
## Learning objectives

- combine custom error subclasses, defensive parsing, `finally` telemetry, and error `cause` reporting,
- isolate malformed records without losing valid data,
- produce a structured import audit report.

## Design notes and edge cases

Write an importer `importCsvUsers(csvText)` that validates header presence (`id,name,email,age`), tracks a `duration` or `cleanupDone` flag in `finally`, throws `CsvFormatError` if the header itself is missing/invalid, and Collect per-line `RowValidationError` objects for bad rows (`age` not integer `13..120`, invalid email, wrong column count) while importing every valid row cleanly and preserving the exact 1-based line numbers for diagnostics.
""", assignment={
    "title": "Resilient CSV record importer",
    "brief": "Build `CsvFormatError` and `RowValidationError` subclasses and an importer that rejects corrupt headers fatally while collecting row-level errors cleanly.",
    "requirements": [
        "Define `CsvFormatError extends Error` (header/structure failures) and `RowValidationError extends Error` (carries `line` and `field`).",
        "Verify header equals `id,name,email,age`; otherwise throw `CsvFormatError`.",
        "Validate each row: 4 fields, non-empty `name`, email containing `@` and `.`, and integer `age` in `13..120`.",
        "Use `try/finally` around the import run to guarantee an `audit.closed = true` cleanup flag is set even on fatal header error.",
        "Return `{ imported, errors, audit }` and test both a mixed valid/invalid batch and a fatal bad-header batch.",
    ],
    "rubric": [("Custom Error hierarchy with fields", 25), ("Fatal header validation vs row isolation", 30),
               ("finally cleanup guarantee", 15), ("Accurate age/email/column checks", 20), ("Clean test output", 10)],
    "hints": ["Trim lines and skip empty trailing lines before validating column count."],
    "solution": C("CSV importer reference solution", r"""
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
""", r"""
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
""", r"""
- Row 2 fails on empty name (`line 3`), row 3 fails on age `9` (`line 4`), while Asha and Cara import cleanly.
- Batch 2 throws `CsvFormatError` immediately on the bad header.
"""),
})

MODULE = M("Error Handling, Debugging and Code Quality", "try/catch/finally, custom Error subclasses, error cause chains, debugging tools and defensive validation.", [
    S("Concepts", "Exceptions, custom errors and debugging.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
