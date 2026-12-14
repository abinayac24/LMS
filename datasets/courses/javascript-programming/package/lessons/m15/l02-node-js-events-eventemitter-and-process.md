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

#### Example: EventEmitter job tracker and process.argv parsing

```js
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
```

Expected output:

```text
Starting 3 tasks
  completed: lint
  handled error: Task deploy failed
  completed: notify
All tasks processed
CLI args: [ '--env', 'prod' ]
```

- Registering `runner.on("error", ...)` prevents `"error"` events from crashing Node.js.
- `process.argv.slice(2)` prints `["--env", "prod"]` as passed via `args`.
