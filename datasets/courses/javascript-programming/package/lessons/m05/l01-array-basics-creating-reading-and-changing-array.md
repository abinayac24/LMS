## Learning objectives

By the end of this lesson you will be able to:

- create arrays and read elements by index,
- add and remove elements at both ends and in the middle,
- search arrays with `indexOf`, `includes`, `find` and `findIndex`,
- distinguish methods that mutate an array from methods that return a new one.

## Creating arrays

An **array** is an ordered list of values. Elements can have any type, even mixed, but in practice an array usually
holds values of one kind.

```js
const empty = [];
const primes = [2, 3, 5, 7];
const matrix = [[1, 2], [3, 4]];          // arrays can contain arrays
const filled = Array(3).fill(0);           // [0, 0, 0]
const range = Array.from({ length: 5 }, (_, i) => i * 10); // [0, 10, 20, 30, 40]
```

## Indexes and length

- Indexes start at 0; the last element is at `length - 1`.
- Reading an index that does not exist gives `undefined` (no error).
- `arr.at(-1)` reads from the end: `-1` is the last element.
- `length` is one more than the highest index. Setting `arr.length = 0` empties an array.

## Adding and removing

| Method | Effect | Returns | Mutates? |
|---|---|---|---|
| `push(x)` | add at end | new length | yes |
| `pop()` | remove last | removed element | yes |
| `unshift(x)` | add at start | new length | yes |
| `shift()` | remove first | removed element | yes |
| `splice(start, deleteCount, ...items)` | remove/insert anywhere | array of removed | yes |
| `slice(start, end)` | copy a part (end excluded) | new array | no |
| `concat(other)` | join arrays | new array | no |
| `toSpliced`, `toSorted`, `toReversed`, `with(i, v)` | non-mutating versions (ES2023) | new array | no |

The difference between mutating and non-mutating methods matters when several parts of a program share the same
array: mutation changes it for everyone.

## Searching

- `indexOf(x)` returns the first index of `x` or `-1`.
- `includes(x)` returns `true`/`false` (and, unlike `indexOf`, finds `NaN`).
- `find(fn)` returns the first element for which the callback returns truthy, or `undefined`.
- `findIndex(fn)` returns its index or `-1`. `findLast` and `findLastIndex` search from the end.

`indexOf` and `includes` compare with `===`, so they cannot find an object by its contents; use `find` with a
callback for that.

## Copying arrays

`const copy = [...original]` or `original.slice()` makes a **shallow** copy: a new array whose elements are the same
values. If the elements are objects, both arrays share those objects. `structuredClone(value)` makes a deep copy.

## Arrays are objects

`typeof []` is `"object"`. Use `Array.isArray(x)` to check for an array. Comparing two arrays with `===` compares
identity, not contents: `[1] === [1]` is `false`.

## Common mistakes

- **Reading `arr[arr.length]`**: one past the end is `undefined`.
- **Confusing `slice` and `splice`**: `slice` copies, `splice` cuts.
- **Expecting `[1, 2] === [1, 2]` to be true.**
- **Thinking `const` arrays cannot change**: `push` still works.

#### Example: Creating, reading and changing arrays

```js
const colors = ["red", "green", "blue"];
console.log(colors[0], colors[2], colors[5], colors.at(-1), colors.length);

colors.push("yellow");
colors.unshift("black");
console.log(colors);

const last = colors.pop();
const first = colors.shift();
console.log(first, last, colors);

const removed = colors.splice(1, 1, "lime", "teal");
console.log(removed, colors);

const part = colors.slice(1, 3);
console.log(part, colors.length);

const range = Array.from({ length: 5 }, (_, i) => i * 10);
console.log(range, Array(3).fill(0));
```

Expected output:

```text
red blue undefined blue 3
[ 'black', 'red', 'green', 'blue', 'yellow' ]
black yellow [ 'red', 'green', 'blue' ]
[ 'green' ] [ 'red', 'lime', 'teal', 'blue' ]
[ 'lime', 'teal' ] 4
[ 0, 10, 20, 30, 40 ] [ 0, 0, 0 ]
```

- `colors[5]` does not exist, so it is `undefined`; `at(-1)` is the last element.
- `splice(1, 1, "lime", "teal")` removes one element at index 1 (`"green"`) and inserts two.
- `slice(1, 3)` copies indexes 1 and 2 without changing `colors`.
- `Array.from({ length: 5 }, fn)` calls `fn(undefined, i)`; `_` is a conventional name for an unused parameter.

#### Example: Searching and copying

```js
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
```

Expected output:

```text
2 -1 true
15 2 undefined
-1
Linus
6 7
Grace
Linus Ken
4 42 false true
```

- `indexOf` with a new object literal finds nothing: it is a different object, even with equal contents.
- The spread copy is a new array, so pushing to it does not change `nums`.
- A shallow copy shares its element objects: renaming through `shallow` also renames in `users`.
- `structuredClone` copies the objects too.
- `toReversed()` returns a reversed copy and leaves `nums` as it was.
