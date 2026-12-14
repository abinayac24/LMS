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
