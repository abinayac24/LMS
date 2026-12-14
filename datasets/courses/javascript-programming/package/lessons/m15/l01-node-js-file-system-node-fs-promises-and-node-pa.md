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

#### Example: Async file I/O, directory scan and cleanup with node:fs/promises

```js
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
```

Expected output:

```text
Found: summary.json isFile: true ext: .json
Parsed: { course: 'JS-101', ok: true }
```

- `fs.mkdtemp` creates a unique temporary directory, and `finally { await fs.rm(..., { recursive: true, force: true }); }` guarantees cleanup.
