const path = "C:\\Users\\dev";
const quote = 'She said "hi" and it\'s fine';
console.log(path);
console.log(quote);
console.log("Tab\tseparated\nnew line");
const report = `Name:\t${"Ana"}
Score:\t${9 * 10}`;
console.log(report);
console.log("caf\u00e9");
const smile = "hi 😀";
console.log(smile.length, [...smile].length);
console.log("apple" < "Banana", "apple".localeCompare("Banana", "en"));
const a = "Hello";
const b = "hello";
console.log(a === b, a.toLowerCase() === b.toLowerCase());
