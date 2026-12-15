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
