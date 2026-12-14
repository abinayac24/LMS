console.log(Number("42"), Number(""), Number("4a"), Number(true), Number(null));
console.log(parseInt("42px", 10), parseFloat("3.75kg"));
console.log(String(123) + "!", String(null), `${undefined}`);
const samples = [0, 1, "", "0", "false", null, undefined, NaN, [], {}];
console.log(samples.map((v) => Boolean(v)).join(" "));
