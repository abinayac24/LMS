## Learning objectives

- Check your understanding of arrays, lists, dictionaries, sets, queues, stacks and collection expressions.

Answer every question, then compare with the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* What is printed by `int[] a = new int[3]; Console.WriteLine(a[1]);`?

- A. Nothing; it does not compile
- B. 0
- C. A random value
- D. null

**Q2.** *(Predict the output)* What does this print?

```csharp
int[] a = { 1, 2, 3 };
int[] b = a;
b[0] = 9;
Console.WriteLine(a[0] + a[^1]);
```

**Q3.** *(Multiple choice (one answer))* For `int[,] g = new int[3, 4];`, what is `g.Length`?

- A. 3
- B. 4
- C. 7
- D. 12

**Q4.** *(True or false)* Reading a key that does not exist with `dict[key]` returns the default value of the value type.

- True
- False

**Q5.** *(Multiple choice (several answers))* Which collections are good choices for fast membership tests (`Contains`) on 100,000 items?

- A. List<T>
- B. HashSet<T>
- C. Dictionary<TKey,TValue> (keys)
- D. Queue<T>

**Q6.** *(Fill in the blank)* A `Stack<T>` returns elements in ___ order (three-letter abbreviation).

**Q7.** *(Find the bug)* This code throws at run time. Why, and how do you fix it?

```csharp
var nums = new List<int> { 1, -2, 3, -4 };
foreach (int n in nums)
{
    if (n < 0) nums.Remove(n);
}
```

**Q8.** *(Predict the output)* What does this print?

```csharp
var q = new Queue<int>();
q.Enqueue(1); q.Enqueue(2); q.Enqueue(3);
q.Dequeue();
Console.WriteLine(q.Peek() + q.Count);
```

**Q9.** *(Short answer)* When would you choose a jagged array (`int[][]`) over a rectangular array (`int[,]`)?

**Q10.** *(Multiple choice (one answer))* What does `HashSet<int> s = [1, 2, 2, 3];` contain?

- A. 4 elements
- B. 3 elements
- C. A compile error
- D. Only the element 2

---

## Answer key

Try every question before reading this part.

**Q1.** B (0)  
New array elements get the default value of their type, which is 0 for int.

**Q2.** 12  
`b` refers to the same array as `a`, so a[0] becomes 9; a[^1] is the last element, 3; 9 + 3 = 12.

**Q3.** D (12)  
Length is the total number of elements: 3 rows x 4 columns = 12. Use GetLength(0) for rows.

**Q4.** False  
The indexer throws KeyNotFoundException; TryGetValue is the safe way to read a key that may be missing.

**Q5.** B (HashSet<T>), C (Dictionary<TKey,TValue> (keys))  
HashSet and dictionary keys use hashing, so lookups stay fast. List and Queue search element by element.

**Q6.** LIFO (last in, first out)  
Push adds on top and Pop removes from the top, so the last element added comes out first. A queue is FIFO.

**Q7.** A list may not be modified inside a foreach over it (InvalidOperationException). Use nums.RemoveAll(n => n < 0) or a backwards for loop.  
The enumerator detects the change and throws on the next step of the loop.

**Q8.** 4  
Dequeue removes 1; Peek returns 2 and two elements remain; 2 + 2 = 4.

**Q9.** When the rows have different lengths, for example the test scores of students who took different numbers of tests.  
A rectangular array forces every row to the same length; a jagged array is an array of independent arrays.

**Q10.** B (3 elements)  
The collection expression adds each value; the set ignores the duplicate 2, leaving 1, 2 and 3.
