const nums = [4, 8, 15, 16, 23, 42];
console.log(nums.indexOf(15), nums.indexOf(99), nums.includes(42));
console.log(nums.find((n) => n > 10), nums.findIndex((n) => n > 10), nums.find((n) => n > 100));

const users = [{ id: 1, name: "Ada" }, { id: 2, name: "Linus" }];
console.log(users.indexOf({ id: 1, name: "Ada" }));
console.log(users.find((u) => u.id === 2).name);

const copy = [...nums];
copy.push(108);
console.log(nums.length, copy.length);

const shallow = [...users];
shallow[0].name = "Grace";
console.log(users[0].name);
const deep = structuredClone(users);
deep[1].name = "Ken";
console.log(users[1].name, deep[1].name);

const sortedCopy = nums.toReversed();
console.log(nums[0], sortedCopy[0], [1] === [1], Array.isArray(nums));
