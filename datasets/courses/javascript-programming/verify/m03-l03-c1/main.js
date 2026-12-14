const fruits = ["apple", "banana", "cherry"];
for (const fruit of fruits) {
  console.log(fruit.toUpperCase());
}
for (const [index, fruit] of fruits.entries()) {
  console.log(`${index + 1}. ${fruit}`);
}
let vowels = 0;
for (const ch of "JavaScript loops") {
  if ("aeiou".includes(ch.toLowerCase())) {
    vowels++;
  }
}
console.log("vowels:", vowels);
