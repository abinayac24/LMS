## Learning objectives

By the end of this lesson you will be able to:

- create and use one-dimensional and two-dimensional arrays,
- loop over arrays and use the `Arrays` helper class,
- avoid index errors.

## What is an array?

An array holds a fixed number of values of the same type, stored one after another. Each value has an **index** starting at **0**.

```java
import java.util.Arrays;

public class ArrayDemo {
    public static void main(String[] args) {
        int[] scores = {70, 85, 90};
        System.out.println(scores.length);
        System.out.println(scores[1]);
        scores[1] = 88;
        System.out.println(Arrays.toString(scores));
    }
}
```

Output:

```text
3
85
[70, 88, 90]
```

`scores.length` is the number of elements (no parentheses). The valid indexes of an array of length 3 are 0, 1 and 2. Using any other index throws an `ArrayIndexOutOfBoundsException`.

## Creating arrays

```java
int[] a = new int[3];           // three ints, all 0
String[] names = new String[2]; // two Strings, both null
double[] prices = {9.5, 12.0};
System.out.println(Arrays.toString(a));
System.out.println(Arrays.toString(names));
```

Output:

```text
[0, 0, 0]
[null, null]
```

New arrays are filled with default values: `0` for numbers, `false` for `boolean`, `null` for objects. The size of an array cannot change after it is created. (Collections, covered in module 14, can grow.)

## Looping over an array

```java
int[] scores = {70, 88, 90};
int sum = 0;
for (int i = 0; i < scores.length; i++) {
    sum += scores[i];
}
System.out.println("Sum = " + sum);

for (int s : scores) {          // enhanced for: read every element
    System.out.println(s);
}
```

Output:

```text
Sum = 248
70
88
90
```

Use the enhanced `for` when you only need to read the values. Use the indexed `for` when you need the position or want to change elements.

## Useful `Arrays` methods

```java
int[] data = {5, 2, 9, 1};
Arrays.sort(data);
System.out.println(Arrays.toString(data));
System.out.println(Arrays.binarySearch(data, 5));
int[] copy = Arrays.copyOf(data, 6);
System.out.println(Arrays.toString(copy));
```

Output:

```text
[1, 2, 5, 9]
2
[1, 2, 5, 9, 0, 0]
```

`binarySearch` only works on a sorted array and returns the index of the value.

## Two-dimensional arrays

An array of arrays models a table.

```java
int[][] grid = {
    {1, 2, 3},
    {4, 5, 6}
};
System.out.println(grid[1][2]);
for (int[] row : grid) {
    System.out.println(Arrays.toString(row));
}
```

Output:

```text
6
[1, 2, 3]
[4, 5, 6]
```

`grid[1][2]` means row 1, column 2 (counting from 0).

## Key points

- Indexes start at 0; the last index is `length - 1`.
- Array size is fixed; new arrays hold default values.
- `Arrays.toString` and `Arrays.sort` save a lot of work.
