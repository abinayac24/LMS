function parkingFee(minutes) {
  const DAILY_MAX = 15;
  if (minutes <= 30) {
    return 0;
  }
  if (minutes > 24 * 60) {
    return Math.ceil(minutes / (24 * 60)) * DAILY_MAX;
  }
  const fee = Math.ceil(minutes / 60) * 2;
  return Math.min(fee, DAILY_MAX);
}
for (const m of [20, 31, 150, 600, 1500]) {
  console.log(`${String(m).padStart(4)} min: ${parkingFee(m).toFixed(2)}`);
}
