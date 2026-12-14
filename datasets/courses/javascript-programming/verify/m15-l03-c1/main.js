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
