## Learning objectives

By the end of this lesson you will be able to:

- declare, create and initialise one-dimensional arrays and read and write their elements,
- use `Length`, indexes from the end (`^1`) and ranges (`1..4`),
- use the static methods of the `Array` class: `Sort`, `Reverse`, `IndexOf`, `Copy`, `Fill`,
- work with rectangular (multi-dimensional) arrays such as `int[,]`,
- build jagged arrays (`int[][]`) whose rows have different lengths,
- explain the default values of array elements and why indexes outside the array throw an exception.

## Why arrays?

So far every value has had its own variable. A program that stores the marks of 30 students would need 30
variables and 30 almost identical lines of code. An **array** stores a fixed number of values of the **same type**
under one name; each value is an **element** reached by its **index**, starting at **0**.

## Declaring and creating arrays

```csharp
int[] scores = new int[5];                 // five ints, all 0
string[] days = { "Mon", "Tue", "Wed" };   // size 3 inferred from the initialiser
double[] prices = new double[] { 1.5, 2.25 };
int[] primes = [2, 3, 5, 7];               // collection expression (C# 12), see lesson 3
```

The type is written `int[]` ("array of int"). `new int[5]` allocates the array; its **length is fixed** for the
rest of its life. If you need to add or remove elements, use a `List<T>` (next lesson).

### Default values

A new array is never filled with garbage: every element gets the **default value** of its type.

| Element type | Default value |
|---|---|
| `int`, `long`, `double`, `decimal` | `0` |
| `bool` | `false` |
| `char` | `'\0'` (the character with code 0) |
| `string` and other reference types | `null` |

### Indexing, `Length`, indexes from the end and ranges

- `scores[0]` is the first element, `scores[scores.Length - 1]` the last.
- `scores[^1]` is a shorter way to write "the last element"; `^2` is the one before it.
- `scores[1..4]` creates a **new** array with the elements at indexes 1, 2 and 3 (the end of a range is
  exclusive). `scores[..2]` means "the first two", `scores[3..]` "from index 3 to the end".

Reading or writing outside `0 .. Length - 1` does not silently corrupt memory as in C: the runtime checks every
access and throws an `IndexOutOfRangeException`. That is safer, but it still stops your program, so keep loops
within the bounds (`i < array.Length`, never `<=`).

### Arrays are reference types

An array variable holds a **reference** to the array object. `int[] b = a;` does not copy the elements; `a` and `b`
then refer to the same array and a change through `b` is visible through `a`. To copy, use `Array.Copy`, the
`Clone()` method or a range (`a[..]`).

## The Array class

`System.Array` provides static helper methods that work on any array:

| Method | What it does |
|---|---|
| `Array.Sort(a)` | Sorts the elements in ascending order (in place) |
| `Array.Reverse(a)` | Reverses the order (in place) |
| `Array.IndexOf(a, x)` | Index of the first element equal to `x`, or `-1` |
| `Array.Copy(src, dest, n)` | Copies the first `n` elements of `src` into `dest` |
| `Array.Fill(a, x)` | Sets every element to `x` |
| `Array.Resize(ref a, n)` | Creates a new array of length `n`, copies the elements and replaces `a` |
| `Array.Exists(a, predicate)` | `true` if any element satisfies a condition |

"In place" means the original array is changed; the method returns nothing.

## Multi-dimensional (rectangular) arrays

A table with rows and columns can be stored in a **rectangular array**. The comma inside the brackets gives the
number of dimensions:

```csharp
int[,] grid = new int[3, 4];      // 3 rows, 4 columns, 12 elements
grid[1, 2] = 7;                   // row 1, column 2
```

- `grid.Rank` is the number of dimensions (2).
- `grid.GetLength(0)` is the number of rows, `grid.GetLength(1)` the number of columns.
- `grid.Length` is the **total** number of elements (12), not the number of rows.

Every row has the same length; that is what "rectangular" means. Three dimensions (`int[,,]`) work the same way.

## Jagged arrays

A **jagged array** is an array of arrays: `int[][]`. Each element is itself an `int[]` that you create separately,
so rows can have different lengths. Use it for data such as "the marks of each student" when students took
different numbers of tests, or for triangular shapes.

```csharp
int[][] rows = new int[3][];      // three rows, each still null
rows[0] = new int[] { 1 };
rows[1] = new int[] { 1, 2, 3 };
rows[2] = new int[2];
```

`rows.Length` is the number of rows; `rows[1].Length` the length of row 1. Note the different syntax:
`grid[1, 2]` for rectangular arrays, `rows[1][2]` for jagged arrays.

| | Rectangular `int[,]` | Jagged `int[][]` |
|---|---|---|
| Row lengths | All equal | Can differ |
| Element access | `a[r, c]` | `a[r][c]` |
| Number of rows | `a.GetLength(0)` | `a.Length` |
| Creation | One `new` | One `new` for the outer array plus one per row |

#### Example: One-dimensional arrays and the Array class

```csharp
int[] scores = { 72, 88, 65, 91, 80 };

Console.WriteLine($"Count: {scores.Length}");
Console.WriteLine($"First: {scores[0]}, last: {scores[^1]}");

int total = 0;
foreach (int score in scores)
{
    total += score;
}
Console.WriteLine($"Total: {total}, average: {(double)total / scores.Length:F1}");

Array.Sort(scores);
Console.WriteLine("Sorted: " + string.Join(", ", scores));
Array.Reverse(scores);
Console.WriteLine("Descending: " + string.Join(", ", scores));
Console.WriteLine($"Index of 80: {Array.IndexOf(scores, 80)}");
Console.WriteLine($"Index of 50: {Array.IndexOf(scores, 50)}");

int[] topThree = new int[3];
Array.Copy(scores, topThree, 3);
Console.WriteLine("Top three: " + string.Join(", ", topThree));
Console.WriteLine("Range [1..4]: " + string.Join(", ", scores[1..4]));

string[] names = new string[3];
int[] zeros = new int[4];
Console.WriteLine($"Default string element is null: {names[0] is null}");
Console.WriteLine("Default ints: " + string.Join(" ", zeros));

int[] alias = scores;
alias[0] = 100;
Console.WriteLine($"scores[0] after changing alias[0]: {scores[0]}");
```

Expected output:

```text
Count: 5
First: 72, last: 80
Total: 396, average: 79.2
Sorted: 65, 72, 80, 88, 91
Descending: 91, 88, 80, 72, 65
Index of 80: 2
Index of 50: -1
Top three: 91, 88, 80
Range [1..4]: 88, 80, 72
Default string element is null: True
Default ints: 0 0 0 0
scores[0] after changing alias[0]: 100
```

- The initialiser `{ 72, 88, 65, 91, 80 }` creates an array of length 5.
- `scores[^1]` is the last element (80 before sorting).
- `(double)total / scores.Length` converts before dividing, so the average is 79.2, not 79; `:F1` prints one
  decimal place.
- `Array.Sort` and `Array.Reverse` change the array itself. After them, 80 is at index 2.
- `Array.IndexOf` returns `-1` when the value is missing.
- `Array.Copy(scores, topThree, 3)` copies the first three elements of the descending array.
- `scores[1..4]` contains indexes 1, 2 and 3; the end of a range is exclusive.
- New arrays are filled with default values: `null` for strings, `0` for ints.
- `alias = scores` copies the reference, not the elements, so `alias[0] = 100` changes `scores[0]` too.

#### Example: A rectangular array as a sales table

```csharp
int[,] sales =
{
    { 120, 135, 150 },
    { 90, 110, 95 },
};
string[] stores = { "North", "South" };
string[] months = { "Jan", "Feb", "Mar" };

int rows = sales.GetLength(0);
int columns = sales.GetLength(1);
Console.WriteLine($"Rank: {sales.Rank}, rows: {rows}, columns: {columns}, cells: {sales.Length}");
Console.WriteLine();

Console.Write($"{"Store",-6}");
foreach (string month in months)
{
    Console.Write($"{month,6}");
}
Console.WriteLine($"{"Total",7}");

int[] columnTotals = new int[columns];
for (int r = 0; r < rows; r++)
{
    int rowTotal = 0;
    Console.Write($"{stores[r],-6}");
    for (int c = 0; c < columns; c++)
    {
        Console.Write($"{sales[r, c],6}");
        rowTotal += sales[r, c];
        columnTotals[c] += sales[r, c];
    }
    Console.WriteLine($"{rowTotal,7}");
}

int grandTotal = 0;
Console.Write($"{"All",-6}");
foreach (int columnTotal in columnTotals)
{
    Console.Write($"{columnTotal,6}");
    grandTotal += columnTotal;
}
Console.WriteLine($"{grandTotal,7}");
```

Expected output:

```text
Rank: 2, rows: 2, columns: 3, cells: 6

Store    Jan   Feb   Mar  Total
North    120   135   150    405
South     90   110    95    295
All      210   245   245    700
```

- `int[,]` declares a two-dimensional array; the nested initialiser fixes 2 rows and 3 columns.
- `GetLength(0)` and `GetLength(1)` give the size of each dimension; `Length` (6) counts all cells.
- `{value,6}` right-aligns in 6 characters, `{value,-6}` left-aligns, so the columns line up.
- The nested loop visits every cell with `sales[r, c]`, building row totals and, in a separate array,
  column totals.

#### Example: A jagged array: Pascal's triangle

```csharp
int[][] triangle = new int[5][];

for (int row = 0; row < triangle.Length; row++)
{
    triangle[row] = new int[row + 1];
    triangle[row][0] = 1;
    triangle[row][row] = 1;
    for (int col = 1; col < row; col++)
    {
        triangle[row][col] = triangle[row - 1][col - 1] + triangle[row - 1][col];
    }
}

foreach (int[] values in triangle)
{
    Console.WriteLine(string.Join(" ", values));
}

int[] lengths = new int[triangle.Length];
for (int i = 0; i < triangle.Length; i++)
{
    lengths[i] = triangle[i].Length;
}
Console.WriteLine("Row lengths: " + string.Join(", ", lengths));
```

Expected output:

```text
1
1 1
1 2 1
1 3 3 1
1 4 6 4 1
Row lengths: 1, 2, 3, 4, 5
```

- `new int[5][]` creates the outer array of five rows; each row starts as `null`.
- Each row is created with its own length (`row + 1`), which is impossible with a rectangular array.
- The first and last elements of a row are 1; each inner element is the sum of the two elements above it.
- `foreach (int[] values in triangle)` visits the rows; `string.Join` prints each row on one line.

## Common mistakes

- **Looping with `i <= array.Length`.** The last valid index is `Length - 1`; `<=` throws
  `IndexOutOfRangeException` on the final iteration.
- **Expecting `=` to copy an array.** It copies the reference; both variables then share one array.
- **Using `Length` for the rows of a rectangular array.** `grid.Length` is the total cell count; use
  `GetLength(0)`.
- **Forgetting to create the rows of a jagged array.** `new int[3][]` gives three `null` rows; `rows[0][0] = 1`
  then throws `NullReferenceException`.
- **Trying to grow an array.** Arrays have a fixed length. Use `List<T>` when the number of elements changes.
- **Printing an array directly.** `Console.WriteLine(scores)` prints `System.Int32[]`; use `string.Join`.

## Key points

- Arrays have a fixed length, zero-based indexes and default-initialised elements.
- `^1` is the last element; `a[1..4]` is a new array with indexes 1 to 3.
- `int[,]` is a rectangular table, `int[][]` an array of independent rows.
