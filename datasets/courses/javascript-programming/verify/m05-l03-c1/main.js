const nums = [10, 9, 1, 100, 25];
console.log([...nums].sort());
console.log(nums.toSorted((a, b) => a - b));
console.log(nums.toSorted((a, b) => b - a));
console.log(nums);

const words = ["banana", "Apple", "cherry", "apple"];
console.log([...words].sort());
console.log(words.toSorted((a, b) => a.localeCompare(b, "en")));

const people = [
  { name: "Ana", city: "Pune", age: 31 },
  { name: "Ben", city: "Delhi", age: 25 },
  { name: "Cy", city: "Pune", age: 40 },
  { name: "Dee", city: "Delhi", age: 25 },
];
const sorted = people.toSorted((a, b) => a.city.localeCompare(b.city) || b.age - a.age);
for (const p of sorted) {
  console.log(p.city, p.age, p.name);
}
