## Learning objectives

- combine `node:fs/promises`, `node:path`, `EventEmitter`, and `process.argv` into a practical Node CLI utility,
- emit structured lifecycle events (`"scan:start"`, `"file:found"`, `"scan:done"`) decoupled from reporting,
- summarize file counts, total bytes, and extension breakdown deterministically.

## Design notes and edge cases

Build a `DirectoryAuditor extends EventEmitter` class that scans a directory tree recursively, ignores hidden dot-files (starting with `"."`), counts files and byte sizes via `fs.stat`, emits `"file"` events with `{ relPath, ext, bytes }`, writes a JSON manifest report to disk, reads it back, and cleans up its temporary workspace in `finally`. Make sure subdirectories without files and hidden directories such as `.git` are handled cleanly without counting hidden configuration files in the final totals, and confirm `audit()` returns zero counts safely on an empty directory.

## Assignment: Evented directory auditor

Build `DirectoryAuditor extends EventEmitter` using `node:fs/promises` and `node:path` to audit a sample directory tree, emit events, and write a JSON summary report.

### Requirements

1. `DirectoryAuditor` extends `EventEmitter` and exposes `async audit(rootDir)`.
2. Walk `rootDir` recursively, skipping files/folders whose name starts with `.`.
3. Emit `'file'` for each non-hidden file with `{ name, ext, bytes }` and `'done'` with the summary.
4. Write `{ totalFiles, totalBytes, byExtension }` to `audit-report.json` inside the temp workspace and verify it reads back cleanly.
5. Clean up the temporary directory inside `finally` even if errors occur.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| EventEmitter subclass & lifecycle events | 25 |
| Recursive scan & hidden-file skip | 25 |
| Byte size & extension aggregation | 20 |
| JSON report write & verification | 15 |
| Guaranteed temp cleanup in finally | 15 |

### Hints

- Sort collected file names alphabetically before printing so console output is deterministic.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Directory auditor reference solution

```js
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
```

Expected output:

```text
  file: guide.md (8B)
  file: index.js (18B)
Audit complete: { totalFiles: 2, totalBytes: 26, byExtension: { '.md': 1, '.js': 1 } }
Verified report totalFiles: 2
```

- Skips `.env`, logs `guide.md` (`8B`) and `index.js` (`18B`), writes `audit-report.json`, and verifies `totalFiles === 2`.
