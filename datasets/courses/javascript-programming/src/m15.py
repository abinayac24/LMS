from h import C, L, M, Q, S, links

L1 = L("Node.js File System (`node:fs/promises`) and `node:path`", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- read, write, append, and inspect files and directories asynchronously with `node:fs/promises`,
- build cross-platform file paths safely using `node:path` (`path.join`, `path.resolve`, `path.extname`),
- create temporary working directories safely (`fs.mkdtemp`) and clean them up in `finally`.

## Built-in `node:` modules

In Node.js, always import built-in modules with the `node:` prefix (`require("node:fs/promises")`, `import path from "node:path"`). That guarantees Node loads its core module rather than an accidentally installed third-party package.

Prefer **`node:fs/promises`** (`await fs.readFile`, `await fs.writeFile`, `await fs.mkdir`, `await fs.rm`) over synchronous `*Sync` calls inside servers — synchronous I/O blocks the entire event loop for all concurrent users! Reserve `*Sync` only for tiny one-shot CLI startup config reads.

## Cross-platform paths with `node:path`

Never concatenate file paths with `"/"` or `"\\"` manually:
- `path.join(dir, "logs", "app.log")` normalizes separators on Windows, macOS, and Linux.
- `path.basename(p)`, `path.dirname(p)`, `path.extname(p)`, and `path.parse(p)` dissect paths reliably.

## Real-world application and common mistakes

Static site generators, log rotators, and file-upload processors use `node:fs/promises` + `node:path` to traverse directories and write output safely across Windows and Linux hosts.

- Forgetting `"utf8"` in `fs.readFile(p, "utf8")` -> receiving a raw `Buffer` instead of a string.
- Using `fs.writeFile` without `{ recursive: true }` on `fs.mkdir(dir, { recursive: true })` when parent directories do not exist yet (`ENOENT`).
- Building paths with string concatenation (`dir + "/" + userInput`) without checking `path.resolve(base, userInput).startsWith(path.resolve(base))` — exposing path-traversal vulnerabilities (`../../etc/passwd`).
""", code=[
    C("Async file I/O, directory scan and cleanup with node:fs/promises", r"""
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");

async function main() {
  const workDir = await fs.mkdtemp(path.join(os.tmpdir(), "js101-fs-"));
  try {
    const sub = path.join(workDir, "reports");
    await fs.mkdir(sub, { recursive: true });
    const file = path.join(sub, "summary.json");
    await fs.writeFile(file, JSON.stringify({ course: "JS-101", ok: true }, null, 2), "utf8");

    const entries = await fs.readdir(sub, { withFileTypes: true });
    for (const ent of entries) {
      console.log("Found:", ent.name, "isFile:", ent.isFile(), "ext:", path.extname(ent.name));
    }
    const raw = await fs.readFile(file, "utf8");
    console.log("Parsed:", JSON.parse(raw));
  } finally {
    await fs.rm(workDir, { recursive: true, force: true });
  }
}
main();
""", r"""
Found: summary.json isFile: true ext: .json
Parsed: { course: 'JS-101', ok: true }
""", r"""
- `fs.mkdtemp` creates a unique temporary directory, and `finally { await fs.rm(..., { recursive: true, force: true }); }` guarantees cleanup.
"""),
], links=links("fs", "path", "node_mosh"))

L2 = L("Node.js Events (`EventEmitter`) and `process`", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- publish and subscribe to custom lifecycle events using `EventEmitter` (`on`, `once`, `off`, `emit`),
- read CLI arguments (`process.argv`), environment variables (`process.env`), and set exit codes (`process.exitCode`),
- handle unhandled `error` events safely on `EventEmitter` instances.

## Event-driven Node architecture

Many core Node objects (HTTP servers, streams, child processes) inherit from `EventEmitter` in `node:events`.
- `emitter.on("data", fn)` subscribes to every `"data"` event.
- `emitter.once("ready", fn)` subscribes once and auto-removes itself after firing.
- **Critical rule:** if an `EventEmitter` emits `"error"` and zero `"error"` listeners are registered, Node throws the error and crashes the process! Always attach an `"error"` listener.

## CLI arguments and `process`

`process.argv` holds `["/path/to/node", "/path/to/script.js", ...userArgs]`, so user arguments start at `process.argv.slice(2)`. Avoid calling `process.exit(1)` abruptly before pending async logs/files flush — prefer setting `process.exitCode = 1;` and letting the event loop drain naturally!

## Real-world application and common mistakes

Task runners, file watchers, and stream pipelines emit `"start"`, `"progress"`, `"error"`, and `"done"` events so callers hook into progress without coupling to internal logic. Always clean up listeners when short-lived subscribers finish so listener arrays don't grow unbounded (`MaxListenersExceededWarning`). When writing CLI utilities, support `--help`, validate unknown flags explicitly, and send diagnostics to `console.error` (`stderr`) so `stdout` remains clean for machine-readable JSON or piped output. Combining `EventEmitter` progress notifications with `process.exitCode` gives callers clean programmatic hooks as well as reliable shell exit codes. Remember to inspect `process.env` defensively with defaults (`process.env.PORT ?? "8080"`) since environment variables arrive as strings or `undefined`.
""", code=[
    C("EventEmitter job tracker and process.argv parsing", r"""
const { EventEmitter } = require("node:events");

class JobRunner extends EventEmitter {
  run(tasks) {
    this.emit("start", tasks.length);
    for (const t of tasks) {
      if (t.fail) {
        this.emit("error", new Error(`Task ${t.name} failed`));
      } else {
        this.emit("done", t.name);
      }
    }
    this.emit("finish");
  }
}

const runner = new JobRunner();
runner.once("start", (n) => console.log(`Starting ${n} tasks`));
runner.on("done", (name) => console.log(`  completed: ${name}`));
runner.on("error", (err) => console.log(`  handled error: ${err.message}`));
runner.on("finish", () => console.log("All tasks processed"));

runner.run([
  { name: "lint", fail: false },
  { name: "deploy", fail: true },
  { name: "notify", fail: false },
]);

console.log("CLI args:", process.argv.slice(2));
""", r"""
Starting 3 tasks
  completed: lint
  handled error: Task deploy failed
  completed: notify
All tasks processed
CLI args: [ '--env', 'prod' ]
""", r"""
- Registering `runner.on("error", ...)` prevents `"error"` events from crashing Node.js.
- `process.argv.slice(2)` prints `["--env", "prod"]` as passed via `args`.
""", args=["--env", "prod"]),
], links=links("events", "process", "nodeintro"))

PRACTICE = L("Practice: Node.js Core Modules", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- scan directories and filter files by extension using `node:fs/promises` and `node:path`,
- parse CLI flags cleanly from `process.argv`,
- build observable components using `EventEmitter` and diagnose unhandled `"error"` crashes.

## Exercise 1 (beginner): Flag parser from `process.argv`

Parse `["--port", "3000", "--verbose", "input.txt"]` into `{ port: 3000, verbose: true, file: "input.txt" }`.

## Exercise 2 (intermediate): Recursive extension counter

Create a temp folder tree with `.js`, `.md`, and `.txt` files, scan it recursively with `fs.readdir(..., { recursive: true, withFileTypes: true })`, and count files per extension.

## Exercise 3 (intermediate): Line-filtering log transformer

Read a multi-line file with `fs.readFile`, keep only `[WARN]`/`[ERROR]` lines, and write a cleaned output file.

## Exercise 4 (debugging): Unhandled EventEmitter `"error"` crash

```js
const bus = new EventEmitter();
bus.emit("error", new Error("disk full")); // CRASHES Node if no 'error' listener exists!
```

`EventEmitter` treats `"error"` specially: if no `"error"` listener is registered, `.emit("error", err)` throws `err` uncaught. Register `bus.on("error", (err) => ...)` before emitting.

## Exercise 5 (advanced): Real-world scenario, JSONL metrics writer

Append structured JSON-Lines (`.jsonl`) records to a temp file, read them back, and compute average latency per endpoint.

## Self-check challenge

Update `parseCli` so unknown flags starting with `--` throw an informative error instead of being treated as positional filenames, and test that `EventEmitter.once` fires only on the first emitted event. Verify also that `fs.rm(..., { recursive: true, force: true })` runs inside `finally` even if an error is thrown mid-scan, and check that empty directories inside the scanned tree do not cause `extCounts` crashes or count directories as files. Add a check that extensionless files such as `Makefile` or `LICENSE` are grouped under `"(none)"` cleanly.
""", code=[
    C("Solutions 1, 2 & 5: argv flags, recursive scan and JSONL aggregator", r"""
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");

function parseCli(argv) {
  const opts = { verbose: false, port: 8080, files: [] };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--verbose") opts.verbose = true;
    else if (argv[i] === "--port" && i + 1 < argv.length) opts.port = Number(argv[++i]);
    else opts.files.push(argv[i]);
  }
  return opts;
}
console.log("Ex1:", parseCli(["--port", "3000", "--verbose", "app.js"]));

async function main() {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), "js101-prac-"));
  try {
    await fs.mkdir(path.join(root, "src"), { recursive: true });
    await fs.writeFile(path.join(root, "README.md"), "# Hi", "utf8");
    await fs.writeFile(path.join(root, "src", "a.js"), "// a", "utf8");
    await fs.writeFile(path.join(root, "src", "b.js"), "// b", "utf8");

    const entries = await fs.readdir(root, { recursive: true, withFileTypes: true });
    const extCounts = {};
    for (const e of entries) {
      if (e.isFile()) {
        const ext = path.extname(e.name);
        extCounts[ext] = (extCounts[ext] ?? 0) + 1;
      }
    }
    console.log("Ex2 ext counts:", extCounts);

    const logFile = path.join(root, "metrics.jsonl");
    const rows = [
      { path: "/api/a", ms: 20 },
      { path: "/api/b", ms: 50 },
      { path: "/api/a", ms: 40 },
    ];
    await fs.writeFile(logFile, rows.map((r) => JSON.stringify(r)).join("\n") + "\n", "utf8");
    const lines = (await fs.readFile(logFile, "utf8")).trim().split("\n").map(JSON.parse);
    const agg = {};
    for (const r of lines) {
      agg[r.path] = agg[r.path] ?? { sum: 0, count: 0 };
      agg[r.path].sum += r.ms;
      agg[r.path].count += 1;
    }
    for (const [k, v] of Object.entries(agg)) {
      console.log(`Ex5 ${k}: avg ${v.sum / v.count}ms`);
    }
  } finally {
    await fs.rm(root, { recursive: true, force: true });
  }
}
main();
""", r"""
Ex1: { verbose: true, port: 3000, files: [ 'app.js' ] }
Ex2 ext counts: { '.md': 1, '.js': 2 }
Ex5 /api/a: avg 30ms
Ex5 /api/b: avg 50ms
""", r"""
- `fs.readdir(root, { recursive: true, withFileTypes: true })` (built into Node 22) walks nested folders without manual recursion.
"""),
])

QUIZ = L("Quiz: Node.js Core Modules", 20, r"""
## Learning objectives

- check your understanding of `node:fs/promises`, `node:path`, `EventEmitter`, and `process`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Why should Node.js servers prefer `fs/promises` (`await fs.readFile(...)`) over `fs.readFileSync(...)`?", 1,
      "Synchronous file I/O blocks the single JavaScript thread and stalls all other concurrent connections.",
      options=["readFileSync does not support UTF-8", "readFileSync blocks the event loop for all concurrent work", "fs/promises deletes files faster", "readFileSync is removed in Node 22"]),
    Q("truefalse", "Calling `fs.readFile(path)` without an encoding argument returns a `Buffer` rather than a string.", True,
      "Pass `'utf8'` as the second argument (or call `.toString('utf8')`) to obtain a decoded string."),
    Q("fill", "In `process.argv`, user-supplied CLI arguments begin at index ______.", "`2`",
      "`process.argv[0]` is the `node` executable and `process.argv[1]` is the script path."),
    Q("mcq", "What happens when an `EventEmitter` emits `'error'` and has zero `'error'` listeners attached?", 2,
      "Node treats an unhandled `'error'` event as an uncaught exception and exits with a failure.",
      options=["It is silently ignored", "It retries once", "Node throws the error as an uncaught exception", "It logs a debug message only"]),
    Q("debug", "Why is `path.join(dir, 'data', 'out.json')` better than `dir + '/data/out.json'`?",
      "`path.join` normalizes slashes and platform path separators across Windows, macOS, and Linux and avoids duplicate slashes.",
      "Never hardcode OS-specific separators."),
    Q("mcq", "Which `EventEmitter` method listens for an event at most one time and then unsubscribes itself?", 0,
      "`emitter.once(event, listener)` runs the callback once and removes it automatically.",
      options=["once()", "on()", "emit()", "first()"]),
    Q("short", "Why is setting `process.exitCode = 1` generally safer than calling `process.exit(1)` immediately?",
      "`process.exit(1)` terminates immediately and can truncate pending async stdout writes or file flushes, whereas `process.exitCode = 1` lets Node exit cleanly once open handles finish.",
      "Use `process.exitCode` when clean shutdown matters."),
    Q("mcq", "Which `node:os` function returns the operating system's standard temporary directory path?", 0,
      "`os.tmpdir()` returns the platform temporary folder (e.g., `/tmp` on Linux/macOS or `AppData\\Local\\Temp` on Windows).",
      options=["os.tmpdir()", "os.homedir()", "path.temp()", "fs.tmp()"]),
])

ASSIGN = L("Assignment: Directory Indexer & Evented File Audit", 55, r"""
## Learning objectives

- combine `node:fs/promises`, `node:path`, `EventEmitter`, and `process.argv` into a practical Node CLI utility,
- emit structured lifecycle events (`"scan:start"`, `"file:found"`, `"scan:done"`) decoupled from reporting,
- summarize file counts, total bytes, and extension breakdown deterministically.

## Design notes and edge cases

Build a `DirectoryAuditor extends EventEmitter` class that scans a directory tree recursively, ignores hidden dot-files (starting with `"."`), counts files and byte sizes via `fs.stat`, emits `"file"` events with `{ relPath, ext, bytes }`, writes a JSON manifest report to disk, reads it back, and cleans up its temporary workspace in `finally`. Make sure subdirectories without files and hidden directories such as `.git` are handled cleanly without counting hidden configuration files in the final totals, and confirm `audit()` returns zero counts safely on an empty directory.
""", assignment={
    "title": "Evented directory auditor",
    "brief": "Build `DirectoryAuditor extends EventEmitter` using `node:fs/promises` and `node:path` to audit a sample directory tree, emit events, and write a JSON summary report.",
    "requirements": [
        "`DirectoryAuditor` extends `EventEmitter` and exposes `async audit(rootDir)`.",
        "Walk `rootDir` recursively, skipping files/folders whose name starts with `.`.",
        "Emit `'file'` for each non-hidden file with `{ name, ext, bytes }` and `'done'` with the summary.",
        "Write `{ totalFiles, totalBytes, byExtension }` to `audit-report.json` inside the temp workspace and verify it reads back cleanly.",
        "Clean up the temporary directory inside `finally` even if errors occur.",
    ],
    "rubric": [("EventEmitter subclass & lifecycle events", 25), ("Recursive scan & hidden-file skip", 25),
               ("Byte size & extension aggregation", 20), ("JSON report write & verification", 15),
               ("Guaranteed temp cleanup in finally", 15)],
    "hints": ["Sort collected file names alphabetically before printing so console output is deterministic."],
    "solution": C("Directory auditor reference solution", r"""
const { EventEmitter } = require("node:events");
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");

class DirectoryAuditor extends EventEmitter {
  async audit(rootDir) {
    const summary = { totalFiles: 0, totalBytes: 0, byExtension: {} };
    const entries = await fs.readdir(rootDir, { recursive: true, withFileTypes: true });
    const files = entries
      .filter((e) => e.isFile() && !e.name.startsWith("."))
      .sort((a, b) => a.name.localeCompare(b.name));

    for (const ent of files) {
      const full = path.join(ent.parentPath ?? rootDir, ent.name);
      const st = await fs.stat(full);
      const ext = path.extname(ent.name) || "(none)";
      summary.totalFiles++;
      summary.totalBytes += st.size;
      summary.byExtension[ext] = (summary.byExtension[ext] ?? 0) + 1;
      this.emit("file", { name: ent.name, ext, bytes: st.size });
    }
    this.emit("done", summary);
    return summary;
  }
}

async function main() {
  const tmp = await fs.mkdtemp(path.join(os.tmpdir(), "js101-audit-"));
  try {
    await fs.mkdir(path.join(tmp, "docs"), { recursive: true });
    await fs.writeFile(path.join(tmp, "index.js"), "console.log('hi');", "utf8");
    await fs.writeFile(path.join(tmp, "docs", "guide.md"), "# Guide\n", "utf8");
    await fs.writeFile(path.join(tmp, ".env"), "SECRET=1", "utf8");

    const auditor = new DirectoryAuditor();
    auditor.on("file", (info) => console.log(`  file: ${info.name} (${info.bytes}B)`));
    auditor.on("done", (s) => console.log("Audit complete:", s));

    const summary = await auditor.audit(tmp);
    const outPath = path.join(tmp, "audit-report.json");
    await fs.writeFile(outPath, JSON.stringify(summary, null, 2), "utf8");
    const check = JSON.parse(await fs.readFile(outPath, "utf8"));
    console.log("Verified report totalFiles:", check.totalFiles);
  } finally {
    await fs.rm(tmp, { recursive: true, force: true });
  }
}
main();
""", r"""
  file: guide.md (8B)
  file: index.js (18B)
Audit complete: { totalFiles: 2, totalBytes: 26, byExtension: { '.md': 1, '.js': 1 } }
Verified report totalFiles: 2
""", r"""
- Skips `.env`, logs `guide.md` (`8B`) and `index.js` (`18B`), writes `audit-report.json`, and verifies `totalFiles === 2`.
"""),
})

MODULE = M("Node.js Core: File System, Paths, Events and Processes", "node:fs/promises, node:path, EventEmitter, process.argv and cross-platform CLI utilities.", [
    S("Concepts", "Files, paths, events and process.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
