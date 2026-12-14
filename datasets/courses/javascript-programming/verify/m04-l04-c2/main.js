function stats(...values) {
  if (values.length === 0) {
    return { count: 0, min: null, max: null, mean: null };
  }
  let min = values[0];
  let max = values[0];
  let total = 0;
  for (const v of values) {
    if (v < min) min = v;
    if (v > max) max = v;
    total += v;
  }
  return { count: values.length, min, max, mean: total / values.length };
}
console.log(stats(4, 8, 15, 16, 23, 42));
console.log(stats());
