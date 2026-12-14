function render(template, data) {
  return template.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (whole, path) => {
    const value = path.split(".").reduce((obj, key) => obj?.[key], data);
    return value === undefined ? `[missing: ${path}]` : String(value);
  });
}
const data = { name: "Ana", user: { city: "Porto", visits: 3 } };
console.log(render("Hi {{name}}, welcome back to {{ user.city }}!", data));
console.log(render("Visit number {{user.visits}}; plan: {{ user.plan }}", data));
