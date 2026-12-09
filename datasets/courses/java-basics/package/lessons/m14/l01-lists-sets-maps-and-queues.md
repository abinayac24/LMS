## Learning objectives

By the end of this lesson you will be able to:

- choose between `ArrayList`, `HashSet`, `HashMap` and queues,
- add, read, update and remove elements,
- iterate over collections and sort them,
- use generics and wrapper types.

## Why collections?

Arrays have a fixed size. The **collections framework** (`java.util`) provides ready-made structures that grow and shrink and offer many useful methods.

![Main collection types: List, Set, Queue and Map](../../files/img/collections-tree.png)

Collections hold objects, so a list of numbers uses the **wrapper type** `Integer` rather than `int`. The type in angle brackets is a **generic**: `ArrayList<String>` is a list that can hold only strings, and the compiler checks it.

## `ArrayList`: an ordered, growable list

```java
import java.util.ArrayList;
import java.util.List;

public class ListDemo {
    public static void main(String[] args) {
        List<String> names = new ArrayList<>();
        names.add("Ana");
        names.add("Ravi");
        names.add("Mia");
        names.add(1, "Leo");              // insert at index 1
        System.out.println(names);
        System.out.println(names.get(2));
        names.remove("Ravi");
        names.set(0, "Anna");
        System.out.println(names.size());
        System.out.println(names.contains("Mia"));
        System.out.println(names);
    }
}
```

Output:

```text
[Ana, Leo, Ravi, Mia]
Ravi
3
true
[Anna, Leo, Mia]
```

Declare the variable with the interface type (`List`) and create the concrete class (`ArrayList`). That keeps your code flexible.

## Iterating and sorting

```java
List<Integer> nums = new ArrayList<>(List.of(5, 2, 9, 1));
Collections.sort(nums);
System.out.println(nums);
Collections.reverse(nums);
System.out.println(nums);

int total = 0;
for (int n : nums) {
    total += n;
}
System.out.println(total);
System.out.println(Collections.max(nums));
```

(Add `import java.util.Collections;`.)

Output:

```text
[1, 2, 5, 9]
[9, 5, 2, 1]
17
9
```

Never add or remove items from a list inside an enhanced `for` over that same list; that throws `ConcurrentModificationException`. Use an `Iterator` or `removeIf` instead:

```java
nums.removeIf(n -> n % 2 == 0);
System.out.println(nums);
```

Output: `[9, 5, 1]`

## `HashSet`: unique values

A **set** keeps each value at most once and does not promise any order.

```java
Set<String> tags = new HashSet<>();
tags.add("java");
tags.add("code");
tags.add("java");
System.out.println(tags.size());
System.out.println(tags.contains("code"));
```

Output:

```text
2
true
```

Use a set to remove duplicates or to test membership quickly. `TreeSet` keeps its elements sorted; `LinkedHashSet` keeps insertion order.

## `HashMap`: key-value pairs

A **map** stores values under unique keys.

```java
Map<String, Integer> marks = new HashMap<>();
marks.put("Ana", 82);
marks.put("Ravi", 75);
marks.put("Ana", 90);                   // replaces the old value
System.out.println(marks.get("Ana"));
System.out.println(marks.getOrDefault("Zed", 0));
System.out.println(marks.containsKey("Ravi"));
System.out.println(marks.size());

for (Map.Entry<String, Integer> e : marks.entrySet()) {
    System.out.println(e.getKey() + " -> " + e.getValue());
}
```

Output (the order of the last two lines comes from the hash codes of the keys: a `HashMap` promises no particular order, so do not rely on it):

```text
90
0
true
2
Ravi -> 75
Ana -> 90
```

Use `TreeMap` when you need the keys sorted, `LinkedHashMap` when you need insertion order.

## Counting with a map

A classic use: counting how often each word appears.

```java
String[] words = {"a", "b", "a", "c", "a", "b"};
Map<String, Integer> count = new TreeMap<>();
for (String w : words) {
    count.put(w, count.getOrDefault(w, 0) + 1);
}
System.out.println(count);
```

Output: `{a=3, b=2, c=1}`

## Queues and stacks

```java
Queue<String> line = new LinkedList<>();
line.add("first");
line.add("second");
System.out.println(line.poll());        // removes and returns the head
System.out.println(line.peek());        // looks at the head without removing

Deque<Integer> stack = new ArrayDeque<>();
stack.push(1);
stack.push(2);
System.out.println(stack.pop());
```

Output:

```text
first
second
2
```

A queue is first in, first out (FIFO). A stack is last in, first out (LIFO).

## Choosing a collection

| Need | Use |
|------|-----|
| Ordered items, access by position | `ArrayList` |
| No duplicates, fast "is it there?" | `HashSet` |
| Look up a value by a key | `HashMap` |
| Everything sorted | `TreeSet` / `TreeMap` |
| First in, first out | `ArrayDeque` / `LinkedList` as `Queue` |

## Key points

- Collections grow automatically and hold objects (use wrapper types such as `Integer`).
- `List` keeps order and allows duplicates; `Set` has unique values; `Map` stores key-value pairs.
- Declare variables with the interface type; do not change a list while looping over it.
