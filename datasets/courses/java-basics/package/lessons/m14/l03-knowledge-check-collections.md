## Knowledge check

1. What advantage does `ArrayList` have over an array?
2. Why do collections use `Integer` instead of `int`?
3. Which collection keeps only unique values?
4. What does `map.put("Ana", 90)` do if `"Ana"` already exists?
5. What does `getOrDefault` return when the key is missing?
6. Which structure is first in, first out?
7. Why must you not remove items from a list inside an enhanced `for` over it?
8. Which map keeps its keys sorted?

## Answer key

1. It grows and shrinks automatically and has many helper methods.
2. Collections hold objects, and `Integer` is the object (wrapper) type of `int`.
3. A `Set`, for example `HashSet`.
4. It replaces the old value with the new one.
5. The default value you supply.
6. A queue.
7. It throws `ConcurrentModificationException`; use an iterator or `removeIf`.
8. `TreeMap`.
