function fetchScore(user, delayMs, fail = false) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (fail) reject(new Error(`${user} unavailable`));
      else resolve({ user, score: user.length * 10 });
    }, delayMs);
  });
}

Promise.resolve("  Asha  ")
  .then((raw) => raw.trim())
  .then((name) => fetchScore(name, 10))
  .then((res) => console.log("Chained:", res))
  .catch((err) => console.log("Error:", err.message));

Promise.all([fetchScore("Asha", 10), fetchScore("Bilal", 5)])
  .then((results) => console.log("all:", results.map((r) => r.user)));

Promise.allSettled([fetchScore("Cara", 5), fetchScore("Dan", 5, true)])
  .then((outcomes) => {
    for (const o of outcomes) {
      console.log("settled:", o.status, o.status === "fulfilled" ? o.value.user : o.reason.message);
    }
  });
