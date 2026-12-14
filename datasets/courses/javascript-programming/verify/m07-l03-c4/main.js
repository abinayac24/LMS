const phone = "Call 555-123-4567 now";
const valid = /^\d{3}-\d{3}-\d{4}$/.test(phone);
const masked = phone.replace(/\d/g, "#");
console.log(valid, masked);
console.log(/^\d{3}-\d{3}-\d{4}$/.test("555-123-4567"));
