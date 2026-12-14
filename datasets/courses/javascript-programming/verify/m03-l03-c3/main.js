for (let row = 1; row <= 4; row++) {
  let line = "";
  for (let col = 1; col <= row; col++) {
    line += "*";
  }
  console.log(line);
}
for (let r = 1; r <= 3; r++) {
  let line = "";
  for (let c = 1; c <= 4; c++) {
    line += String(r * c).padStart(3);
  }
  console.log(line);
}
