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
