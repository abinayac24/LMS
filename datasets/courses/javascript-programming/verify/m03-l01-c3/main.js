function canEnter(person) {
  if (!person) {
    return "no person given";
  }
  if (person.age < 12) {
    return `${person.name}: must be accompanied`;
  }
  if (!person.hasTicket) {
    return `${person.name}: please buy a ticket`;
  }
  return `${person.name}: welcome`;
}
console.log(canEnter({ name: "Mia", age: 10, hasTicket: true }));
console.log(canEnter({ name: "Leo", age: 30, hasTicket: false }));
console.log(canEnter({ name: "Ada", age: 25, hasTicket: true }));
console.log(canEnter(null));
