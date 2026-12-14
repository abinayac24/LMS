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
