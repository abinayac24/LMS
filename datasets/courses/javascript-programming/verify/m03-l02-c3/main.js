for (let i = 1; i <= 10; i++) {
  if (i % 3 === 0) {
    continue;
  }
  if (i > 7) {
    break;
  }
  console.log("i =", i);
}

let found = null;
outer: for (let r = 0; r < 3; r++) {
  for (let c = 0; c < 3; c++) {
    if (r * c === 2) {
      found = `row ${r}, col ${c}`;
      break outer;
    }
  }
}
console.log("first product of 2 at", found);
