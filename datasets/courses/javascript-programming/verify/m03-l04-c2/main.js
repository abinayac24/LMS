for (const year of [1900, 2000, 2024, 2026]) {
  const leap = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
  console.log(year, leap ? "is a leap year" : "is not a leap year");
}
