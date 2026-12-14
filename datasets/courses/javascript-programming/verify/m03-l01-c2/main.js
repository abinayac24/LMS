function describe(day) {
  switch (day) {
    case "sat":
    case "sun":
      return "weekend";
    case "fri":
      return "almost weekend";
    case "mon":
    case "tue":
    case "wed":
    case "thu":
      return "weekday";
    default:
      return "unknown day";
  }
}
for (const d of ["mon", "fri", "sun", "xyz"]) {
  console.log(d, "->", describe(d));
}
let code = "1";
switch (code) {
  case 1:
    console.log("matched the number 1");
    break;
  default:
    console.log("no match: switch uses ===");
}
