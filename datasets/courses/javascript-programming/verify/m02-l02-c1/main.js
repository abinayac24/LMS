const values = [42, 3.5, "text", true, undefined, null, 10n, Symbol("id"), { a: 1 }, [1, 2], function f() {}];
for (const v of values) {
  console.log(String(typeof v).padEnd(10), Array.isArray(v) ? "(array)" : "");
}
