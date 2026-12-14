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
