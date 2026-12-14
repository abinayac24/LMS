function executeJob(job) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (job.shouldFail) reject(new Error(`job ${job.id} crashed`));
      else resolve({ id: job.id, ms: job.delayMs });
    }, job.delayMs);
  });
}

function withTimeout(promise, timeoutMs, id) {
  const timer = new Promise((_, reject) => {
    setTimeout(() => reject(new Error(`job ${id} timed out after ${timeoutMs}ms`)), timeoutMs);
  });
  return Promise.race([promise, timer]);
}

function runJobs(jobs, timeoutMs) {
  const wrapped = jobs.map((j) => withTimeout(executeJob(j), timeoutMs, j.id));
  return Promise.allSettled(wrapped).then((outcomes) => {
    const details = outcomes.map((o, idx) => ({
      id: jobs[idx].id,
      status: o.status,
      info: o.status === "fulfilled" ? `ok (${o.value.ms}ms)` : o.reason.message,
    }));
    const okCount = details.filter((d) => d.status === "fulfilled").length;
    return { okCount, failCount: details.length - okCount, details };
  });
}

const jobs = [
  { id: "J1", delayMs: 10, shouldFail: false },
  { id: "J2", delayMs: 5, shouldFail: true },
  { id: "J3", delayMs: 80, shouldFail: false },
  { id: "J4", delayMs: 15, shouldFail: false },
];

runJobs(jobs, 35).then((report) => {
  console.log(`Summary: ok=${report.okCount}, failed=${report.failCount}`);
  for (const d of report.details) {
    console.log(`  ${d.id}: ${d.status} -> ${d.info}`);
  }
});
