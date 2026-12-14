const delay = (ms, val) => new Promise((r) => setTimeout(() => r(val), ms));

async function fetchProfile(id) {
  if (id <= 0) throw new RangeError("id must be positive");
  return delay(10, { id, name: "Asha" });
}

async function fetchBadges(id) {
  return delay(10, ["early-bird", `user-${id}`]);
}

async function loadDashboard(id) {
  try {
    const [profile, badges] = await Promise.all([fetchProfile(id), fetchBadges(id)]);
    return { ok: true, profile, badges };
  } catch (err) {
    return { ok: false, error: err.message };
  }
}

async function main() {
  console.log(await loadDashboard(7));
  console.log(await loadDashboard(-1));
}
main();
