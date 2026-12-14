const delay = (ms, value) => new Promise((resolve) => setTimeout(() => resolve(value), ms));

function withTimeout(promise, ms) {
  const timer = new Promise((_, reject) => setTimeout(() => reject(new Error("Timed out")), ms));
  return Promise.race([promise, timer]);
}

function retry(fn, attempts) {
  return fn().catch((err) => {
    if (attempts <= 1) throw err;
    return retry(fn, attempts - 1);
  });
}

let tries = 0;
const flaky = () => {
  tries++;
  return tries < 3 ? Promise.reject(new Error(`fail #${tries}`)) : Promise.resolve("recovered!");
};

withTimeout(delay(5, "fast-ok"), 50)
  .then((v) => console.log("Ex2 fast:", v))
  .then(() => withTimeout(delay(50, "slow"), 5))
  .catch((err) => console.log("Ex2 slow:", err.message))
  .then(() => retry(flaky, 4))
  .then((res) => console.log("Ex3 retry:", res, "tries:", tries))
  .then(() => Promise.allSettled([
    delay(5, "auth"),
    Promise.reject(new Error("billing unreachable")),
    delay(5, "search"),
  ]))
  .then((health) => {
    for (const h of health) {
      console.log("Ex5:", h.status === "fulfilled" ? `UP ${h.value}` : `DOWN (${h.reason.message})`);
    }
  });
