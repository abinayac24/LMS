function bmi(weightKg, heightM) {
  return Math.round((weightKg / (heightM * heightM)) * 10) / 10;
}
function bmiCategory(value) {
  if (value < 18.5) return "underweight";
  if (value < 25) return "normal";
  if (value < 30) return "overweight";
  return "obese";
}
for (const [name, w, h] of [["Ana", 52, 1.7], ["Ben", 80, 1.8], ["Cy", 95, 1.75]]) {
  const value = bmi(w, h);
  console.log(`${name}: ${value} (${bmiCategory(value)})`);
}
