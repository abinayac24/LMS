class SessionStore {
  #sessions = new Map();
  #nowFn;
  constructor(nowFn = () => Date.now()) { this.#nowFn = nowFn; }

  issue(userId, ttlMs) {
    const token = `tok_${userId}_${this.#nowFn()}`;
    this.#sessions.set(token, { userId, expiresAt: this.#nowFn() + ttlMs });
    return token;
  }

  verify(token) {
    const rec = this.#sessions.get(token);
    if (!rec || this.#nowFn() > rec.expiresAt) {
      this.#sessions.delete(token);
      return null;
    }
    return rec.userId;
  }
}

let clock = 1000;
const auth = new SessionStore(() => clock);
const tok = auth.issue("u42", 500);
console.log("t=1200:", auth.verify(tok));
clock = 1600;
console.log("t=1600 expired:", auth.verify(tok));
