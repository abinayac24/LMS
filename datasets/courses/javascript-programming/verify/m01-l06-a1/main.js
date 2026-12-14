// Profile printer: shows a learner's details and two derived values.
const CURRENT_YEAR = 2026;
const COURSE_WEEKS = 12;

const name = "Ravi Kumar";
const city = "Chennai";
const birthYear = 2004;
const hoursPerWeek = 6;

const age = CURRENT_YEAR - birthYear;
const totalHours = hoursPerWeek * COURSE_WEEKS;
const border = "=".repeat(30);

console.log(border);
console.log(`${"Name".padEnd(12)}: ${name}`);
console.log(`${"City".padEnd(12)}: ${city}`);
console.log(`${"Age in 2026".padEnd(12)}: ${age}`);
console.log(`${"Hours/week".padEnd(12)}: ${hoursPerWeek}`);
console.log(`${"Course hours".padEnd(12)}: ${totalHours}`);
console.log(border);
