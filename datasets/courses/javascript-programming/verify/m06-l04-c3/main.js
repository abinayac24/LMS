function groupBy(list, keyFn) {
  const groups = {};
  for (const item of list) {
    const key = keyFn(item);
    (groups[key] ??= []).push(item);
  }
  return groups;
}
const fruits = ["apple", "avocado", "banana", "blueberry", "cherry"];
console.log(groupBy(fruits, (f) => f[0]));
console.log(groupBy([1, 2, 3, 4, 5, 6], (n) => (n % 2 === 0 ? "even" : "odd")));
