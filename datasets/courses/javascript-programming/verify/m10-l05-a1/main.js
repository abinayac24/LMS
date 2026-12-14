class Student {
  #id; #name; #email;
  constructor(id, name, email) {
    if (!Student.isValidEmail(email)) throw new Error(`Invalid email: ${email}`);
    this.#id = id;
    this.#name = name;
    this.#email = email;
  }
  static isValidEmail(email) { return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email); }
  get id() { return this.#id; }
  get name() { return this.#name; }
  get email() { return this.#email; }
}

class Course {
  #code; #title; #capacity; #enrolled = new Set();
  constructor(code, title, capacity) {
    if (capacity < 1) throw new RangeError("Capacity must be >= 1");
    this.#code = code;
    this.#title = title;
    this.#capacity = capacity;
  }
  get code() { return this.#code; }
  get title() { return this.#title; }
  get seatsLeft() { return this.#capacity - this.#enrolled.size; }
  hasStudent(id) { return this.#enrolled.has(id); }
  _addId(id) {
    if (this.#enrolled.has(id)) return { ok: false, reason: "already enrolled" };
    if (this.seatsLeft <= 0) return { ok: false, reason: "course full" };
    this.#enrolled.add(id);
    return { ok: true };
  }
  _removeId(id) {
    return this.#enrolled.delete(id) ? { ok: true } : { ok: false, reason: "not enrolled" };
  }
  rosterIds() { return [...this.#enrolled].sort(); }
}

class EnrolmentRegistry {
  #students = new Map();
  registerStudent(s) { this.#students.set(s.id, s); }
  enrol(studentId, course) {
    if (!this.#students.has(studentId)) return { ok: false, reason: "unknown student" };
    return course._addId(studentId);
  }
  drop(studentId, course) { return course._removeId(studentId); }
  printRoster(course) {
    const names = course.rosterIds().map((id) => `${id}:${this.#students.get(id).name}`);
    console.log(`${course.code} (${course.seatsLeft} seats left): ${names.join(", ") || "empty"}`);
  }
}

const reg = new EnrolmentRegistry();
const s1 = new Student("S02", "Bilal", "bilal@uni.test");
const s2 = new Student("S01", "Asha", "asha@uni.test");
const s3 = new Student("S03", "Cara", "cara@uni.test");
[s1, s2, s3].forEach((s) => reg.registerStudent(s));

const js = new Course("JS-101", "JavaScript", 2);
console.log("Enrol S02:", reg.enrol("S02", js));
console.log("Dup S02:", reg.enrol("S02", js));
console.log("Enrol S01:", reg.enrol("S01", js));
console.log("Full S03:", reg.enrol("S03", js));
reg.printRoster(js);

console.log("Drop S02:", reg.drop("S02", js));
console.log("Enrol S03:", reg.enrol("S03", js));
reg.printRoster(js);
