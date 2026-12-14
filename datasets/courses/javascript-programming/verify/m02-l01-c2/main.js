const level = "outer";
{
  const level = "inner";
  console.log("inside block:", level);
}
console.log("outside block:", level);

if (true) {
  var leaky = "var ignores blocks";
  let tidy = "let stays in the block";
}
console.log(leaky);
console.log(typeof tidy);

try {
  console.log(early);
  let early = 1;
} catch (err) {
  console.log(err.name + ": " + err.message);
}
