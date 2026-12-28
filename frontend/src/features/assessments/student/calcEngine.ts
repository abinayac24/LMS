/**
 * Calculator expression evaluator for the assessment screen. A small recursive-descent parser:
 * there is deliberately NO eval / Function. Supports + - * / ^ %, parentheses, unary minus,
 * postfix factorial, constants (pi, e) and, in scientific mode, common functions.
 */
export type CalcMode = "basic" | "scientific";

export class CalcError extends Error {}

type Tok = { t: "num"; v: number } | { t: "id"; v: string } | { t: "op"; v: string };

const FUNCS: Record<string, (x: number, deg: boolean) => number> = {
  sin: (x, d) => Math.sin(d ? (x * Math.PI) / 180 : x),
  cos: (x, d) => Math.cos(d ? (x * Math.PI) / 180 : x),
  tan: (x, d) => Math.tan(d ? (x * Math.PI) / 180 : x),
  asin: (x, d) => (d ? (Math.asin(x) * 180) / Math.PI : Math.asin(x)),
  acos: (x, d) => (d ? (Math.acos(x) * 180) / Math.PI : Math.acos(x)),
  atan: (x, d) => (d ? (Math.atan(x) * 180) / Math.PI : Math.atan(x)),
  sqrt: (x) => Math.sqrt(x),
  cbrt: (x) => Math.cbrt(x),
  log: (x) => Math.log10(x),
  ln: (x) => Math.log(x),
  abs: (x) => Math.abs(x),
  exp: (x) => Math.exp(x),
};
const CONSTS: Record<string, number> = { pi: Math.PI, e: Math.E };

function tokenize(src: string): Tok[] {
  const out: Tok[] = [];
  let i = 0;
  while (i < src.length) {
    const c = src[i];
    if (c === " ") { i++; continue; }
    const num = /^(\d+\.?\d*|\.\d+)(e[+-]?\d+)?/i.exec(src.slice(i));
    if (num && /[\d.]/.test(c)) {
      // "2e" / "2e3" is a number only when digits follow the exponent marker; otherwise keep "e" a constant
      out.push({ t: "num", v: Number(num[0]) });
      i += num[0].length;
      continue;
    }
    const id = /^[a-z]+/i.exec(src.slice(i));
    if (id) { out.push({ t: "id", v: id[0].toLowerCase() }); i += id[0].length; continue; }
    if ("+-*/^%()!×÷−√".includes(c)) {
      out.push({ t: "op", v: c === "×" ? "*" : c === "÷" ? "/" : c === "−" ? "-" : c });
      i++;
      continue;
    }
    throw new CalcError("Unexpected character");
  }
  return out;
}

/** Evaluate an expression. Throws CalcError for anything malformed; never executes input as code. */
export function evaluate(src: string, opts: { mode?: CalcMode; degrees?: boolean } = {}): number {
  const mode = opts.mode ?? "basic";
  const deg = opts.degrees ?? true;
  if (src.length > 200) throw new CalcError("Expression too long");
  const toks = tokenize(src);
  let p = 0;
  const peek = () => toks[p];
  const isOp = (v: string) => peek()?.t === "op" && (peek() as { v: string }).v === v;

  function expr(): number {
    let v = term();
    for (;;) {
      if (isOp("+")) { p++; v += term(); }
      else if (isOp("-")) { p++; v -= term(); }
      else return v;
    }
  }
  function term(): number {
    let v = unary();
    for (;;) {
      if (isOp("*")) { p++; v *= unary(); }
      else if (isOp("/")) {
        p++;
        const d = unary();
        if (d === 0) throw new CalcError("Cannot divide by zero");
        v /= d;
      } else if (isOp("%")) {
        // "a % b" is a modulo; a trailing "%" (e.g. 50%) is a percentage handled in postfix()
        const next = toks[p + 1];
        if (next && (next.t === "num" || next.t === "id" || (next.t === "op" && (next.v === "(" || next.v === "-")))) {
          p++;
          const d = unary();
          if (d === 0) throw new CalcError("Cannot divide by zero");
          v %= d;
        } else return v;
      } else if (peek() && (peek().t === "num" || peek().t === "id" || isOp("("))) {
        v *= unary(); // implicit multiplication: 2(3+1), 3pi
      } else return v;
    }
  }
  function unary(): number {
    if (isOp("-")) { p++; return -unary(); }
    if (isOp("+")) { p++; return unary(); }
    return power();
  }
  function power(): number {
    const base = postfix();
    if (isOp("^")) { p++; return Math.pow(base, unary()); }
    return base;
  }
  function postfix(): number {
    let v = primary();
    for (;;) {
      if (isOp("!")) {
        p++;
        if (!Number.isInteger(v) || v < 0 || v > 170) throw new CalcError("Invalid factorial");
        let f = 1;
        for (let k = 2; k <= v; k++) f *= k;
        v = f;
      } else if (isOp("%")) {
        const next = toks[p + 1];
        if (next && (next.t === "num" || next.t === "id" || (next.t === "op" && (next.v === "(" || next.v === "-")))) return v;
        p++;
        v /= 100;
      } else return v;
    }
  }
  function primary(): number {
    const t = peek();
    if (!t) throw new CalcError("Incomplete expression");
    if (t.t === "num") { p++; return t.v; }
    if (t.t === "op" && t.v === "(") {
      p++;
      const v = expr();
      if (!isOp(")")) throw new CalcError("Missing )");
      p++;
      return v;
    }
    if (t.t === "op" && t.v === "√") { p++; return Math.sqrt(unary()); }
    if (t.t === "id") {
      p++;
      if (t.v in CONSTS) return CONSTS[t.v];
      if (mode === "scientific" && t.v in FUNCS) {
        if (!isOp("(")) throw new CalcError(`${t.v} needs ( )`);
        p++;
        const arg = expr();
        if (!isOp(")")) throw new CalcError("Missing )");
        p++;
        return FUNCS[t.v](arg, deg);
      }
      throw new CalcError("Unknown name");
    }
    throw new CalcError("Unexpected symbol");
  }

  const result = expr();
  if (p < toks.length) throw new CalcError("Unexpected symbol");
  if (!Number.isFinite(result)) throw new CalcError("Result is not a number");
  return result;
}

/** Tidy display: trims floating-point noise (0.1+0.2 -> 0.3). */
export function formatResult(n: number): string {
  if (Math.abs(n) >= 1e15 || (n !== 0 && Math.abs(n) < 1e-9)) return n.toExponential(8).replace(/\.?0+e/, "e");
  return String(Number(n.toPrecision(12)));
}
