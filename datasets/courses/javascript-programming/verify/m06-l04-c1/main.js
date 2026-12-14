const contact = { name: "Mei", phone: "555-0101", emails: ["mei@example.com"] };
contact.company = "Northwind";
delete contact.phone;
for (const [key, value] of Object.entries(contact)) {
  console.log(`${key}: ${Array.isArray(value) ? value.join(", ") : value}`);
}
