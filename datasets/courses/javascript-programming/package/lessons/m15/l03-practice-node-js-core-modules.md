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

#### Example: Solutions 1, 2 & 5: argv flags, recursive scan and JSONL aggregator

```js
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
```

Expected output:

```text
Ex1: { verbose: true, port: 3000, files: [ 'app.js' ] }
Ex2 ext counts: { '.md': 1, '.js': 2 }
Ex5 /api/a: avg 30ms
Ex5 /api/b: avg 50ms
```

- `fs.readdir(root, { recursive: true, withFileTypes: true })` (built into Node 22) walks nested folders without manual recursion.
