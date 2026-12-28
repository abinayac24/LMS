// Assessment calculator (node --test). Pure expression evaluation, no eval.
import assert from "node:assert/strict";
import test from "node:test";
import { CalcError, evaluate, formatResult } from "./calcEngine.ts";

const ev = (s, o) => formatResult(evaluate(s, o));

test("basic arithmetic and precedence", () => {
  assert.equal(ev("2+3*4"), "14");
  assert.equal(ev("(2+3)*4"), "20");
  assert.equal(ev("10/4"), "2.5");
  assert.equal(ev("2^3^2"), "512");
  assert.equal(ev("-2^2"), "-4");
  assert.equal(ev("0.1+0.2"), "0.3");
  assert.equal(ev("2(3+1)"), "8");
});

test("percent, modulo and factorial", () => {
  assert.equal(ev("50%"), "0.5");
  assert.equal(ev("200*10%"), "20");
  assert.equal(ev("10%3"), "1");
  assert.equal(ev("5!"), "120");
});

test("scientific functions only in scientific mode", () => {
  assert.equal(ev("sqrt(16)", { mode: "scientific" }), "4");
  assert.equal(ev("sin(90)", { mode: "scientific", degrees: true }), "1");
  assert.equal(ev("log(1000)", { mode: "scientific" }), "3");
  assert.equal(ev("pi", { mode: "basic" }), "3.14159265359");
  assert.throws(() => evaluate("sqrt(16)", { mode: "basic" }), CalcError);
});

test("malformed or dangerous input is rejected, never executed", () => {
  for (const bad of ["1/0", "2+", "(1", "alert(1)", "1;2", "constructor", "2**", "a b"]) {
    assert.throws(() => evaluate(bad, { mode: "scientific" }), CalcError, bad);
  }
  assert.throws(() => evaluate("1".repeat(300)), CalcError);
});
