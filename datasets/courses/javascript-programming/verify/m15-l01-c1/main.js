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
