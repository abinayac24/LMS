function finalPrice(total, { member = false, coupon = "" } = {}) {
  const memberPrice = member ? total * 0.9 : total;
  const couponPrice = coupon === "WELCOME" ? total * 0.85 : total;
  let price = Math.min(memberPrice, couponPrice);
  if (total > 100) {
    price -= 5;
  }
  return Math.round(price * 100) / 100;
}
console.log(finalPrice(80));
console.log(finalPrice(80, { member: true }));
console.log(finalPrice(200, { member: true, coupon: "WELCOME" }));
console.log(finalPrice(120, { coupon: "SPRING" }));
