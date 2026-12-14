class BankAccount {
  #owner;
  #balance;
  static #nextId = 100;
  #id;

  constructor(owner, initialBalance = 0) {
    if (initialBalance < 0) throw new RangeError("Initial balance cannot be negative");
    this.#id = ++BankAccount.#nextId;
    this.#owner = owner;
    this.#balance = initialBalance;
  }

  get id() { return this.#id; }
  get owner() { return this.#owner; }
  get balance() { return this.#balance; }

  deposit(amount) {
    if (amount <= 0) return false;
    this.#balance += amount;
    return true;
  }

  withdraw(amount) {
    if (amount <= 0 || amount > this.#balance) return false;
    this.#balance -= amount;
    return true;
  }

  static transfer(from, to, amount) {
    if (!from.withdraw(amount)) return false;
    to.deposit(amount);
    return true;
  }
}

const a = new BankAccount("Asha", 500);
const b = new BankAccount("Bilal", 100);
console.log("Transfer 200 ok?", BankAccount.transfer(a, b, 200));
console.log("Transfer 900 ok?", BankAccount.transfer(a, b, 900));
console.log(`#${a.id} ${a.owner}: ${a.balance}, #${b.id} ${b.owner}: ${b.balance}`);
