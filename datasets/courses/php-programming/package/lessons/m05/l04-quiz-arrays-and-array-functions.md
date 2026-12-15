## Learning objectives

Test your command of PHP indexed vs associative arrays, `isset` vs `array_key_exists`, parameter ordering in higher-order array functions, and in-place sorting semantics.

## Instructions

Reason carefully through every code snippet before opening the Answer Key.

## Questions

**Q1.** *(Find the bug)* Why does `$sorted = sort($items);` leave `$sorted` equal to `true` (`1`) instead of an array?

**Q2.** *(True or false)* When `$user = ['phone' => null];`, `isset($user['phone'])` returns `true`.

- True
- False

**Q3.** *(Multiple choice (one answer))* What happens to array indexes after running `$evens = array_filter([1, 2, 3, 4], fn($n) => $n % 2 === 0);`?

- A. Keys reset to [0, 1]
- B. Original keys [1, 3] are preserved
- C. It sorts values ascending
- D. It throws a Warning

**Q4.** *(Short answer)* Which single PHP function turns a list of `['id' => 7, 'name' => 'Asha']` records into an associative lookup map keyed by `'id'`?

**Q5.** *(Predict the output)* What does `json_encode(array_filter(['a', 'b', 'c'], fn($x) => $x !== 'a'))` produce without `array_values`?

---

## Answer key

Try every question before reading this part.

**Q1.** `sort()` modifies `$items` in place by reference and returns a boolean indicating success; call `sort($items);` on its own line and use `$items`.  
All PHP `sort`, `asort`, `ksort`, and `usort` functions mutate in place.

**Q2.** False  
`isset` returns `false` if the key is missing OR its value is `null`; use `array_key_exists('phone', $user)` to detect existing `null` keys.

**Q3.** B (Original keys [1, 3] are preserved)  
`array_filter` preserves original keys (`[1 => 2, 3 => 4]`); wrap with `array_values(...)` if sequential `0, 1` list keys are needed (e.g. for JSON arrays).

**Q4.** `array_column($records, null, 'id')` indexes all rows by `'id'` cleanly in one call.  
Passing `null` as the second argument preserves the entire row array as the map value.

**Q5.** `{"1":"b","2":"c"}` — a JSON object instead of a JSON array, because key `0` was removed!  
Always wrap filtered lists in `array_values(...)` before encoding to JSON arrays!
