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

#### Example: Custom Error hierarchy, error cause and finally cleanup

```js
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
```

Expected output:

```text
Port ok: 8080
ValidationError [port]: Invalid port "abc"
ValidationError [port]: Invalid port "70000"
```

- `this.name = this.constructor.name` automatically sets `"ValidationError"` on subclasses.
- Re-throwing unrecognized errors (`else { throw err; }`) prevents masking real bugs.
