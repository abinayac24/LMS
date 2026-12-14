const userSettings = { timeout: 0, retries: undefined, name: "" };
const settings = {
  timeout: userSettings.timeout ?? 30,
  retries: userSettings.retries ?? 3,
  name: userSettings.name ?? "service",
};
console.log(settings);
const wrong = { timeout: userSettings.timeout || 30, name: userSettings.name || "service" };
console.log(wrong);
