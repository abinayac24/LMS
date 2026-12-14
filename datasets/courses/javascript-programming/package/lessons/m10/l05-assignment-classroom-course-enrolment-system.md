## Learning objectives

- design cooperating ES classes (`Course`, `Student`, `EnrolmentRegistry`) with `#private` fields and invariants,
- use `get` accessors, `static` helpers, and composition cleanly,
- enforce capacity limits and prevent duplicate enrolments with clear error/status reporting.

## Design notes and edge cases

Enforce seat capacity inside `Course` (`#capacity`, `#enrolled` Set of student IDs) so callers cannot push into `#enrolled` directly. Include a `Course.fromConfig({ code, title, capacity })` static factory and a `get seatsLeft()` computed getter. Test double enrolment, capacity overflow, dropping a student (freeing the seat!), and summary formatting so every branch of `EnrolmentRegistry` is exercised cleanly. Check also that dropping an unknown student ID returns `{ ok: false, reason: "not enrolled" }` rather than throwing.

## Assignment: Classroom course and enrolment system

Build `Student`, `Course`, and `EnrolmentRegistry` classes with `#private` fields, seat-capacity invariants, drop/enrol transitions, and a roster report.

### Requirements

1. `Student` stores `#id`, `#name`, `#email` with getters and `static isValidEmail(email)` validation.
2. `Course` stores `#code`, `#title`, `#capacity`, and `#enrolled` (`Set`), exposing `get seatsLeft()` and `isFull()`.
3. `EnrolmentRegistry` coordinates `enrol(student, course)` and `drop(studentId, course)` returning `{ ok, reason }` results.
4. Prevent duplicate enrolment of the same student in a course and reject enrolment when `seatsLeft === 0`.
5. Print course roster sorted by student ID and show seat availability before and after dropping a student.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Encapsulation with #private fields | 25 |
| Getters and static validation | 20 |
| Capacity and duplicate invariants | 25 |
| Clean drop & re-enrol transitions | 15 |
| Sorted roster & code clarity | 15 |

### Hints

- Store `Student` objects in `EnrolmentRegistry`'s `Map` by ID while `Course.#enrolled` tracks student IDs.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Enrolment system reference solution

```js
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
```

Expected output:

```text
Enrol S02: { ok: true }
Dup S02: { ok: false, reason: 'already enrolled' }
Enrol S01: { ok: true }
Full S03: { ok: false, reason: 'course full' }
JS-101 (0 seats left): S01:Asha, S02:Bilal
Drop S02: { ok: true }
Enrol S03: { ok: true }
JS-101 (0 seats left): S01:Asha, S03:Cara
```

- Enrolling `S02` twice is rejected; `S03` is rejected when capacity (2) is full, then succeeds once `S02` drops.
- `rosterIds()` sorts IDs so `S01` appears before `S03`.
