const account = {
  owner: "Ravi",
  balance: 100,
  deposit(amount) {
    this.balance += amount;
    return this.balance;
  },
  describe() {
    return `${this.owner} has ${this.balance}`;
  },
};
account.deposit(50);
console.log(account.describe());

const prices = { tea: 2, coffee: 3, cake: 4.5 };
for (const [item, price] of Object.entries(prices)) {
  console.log(`${item}: ${price.toFixed(2)}`);
}
console.log(Object.keys(prices), Object.values(prices));
const raised = Object.fromEntries(Object.entries(prices).map(([k, v]) => [k, Math.round(v * 110) / 100]));
console.log(raised);

const order = { z: 1, 10: "ten", a: 2, 2: "two" };
console.log(Object.keys(order));

const frozen = Object.freeze({ level: 1 });
frozen.level = 2;
console.log(frozen.level);
