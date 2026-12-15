bool IsPrime(int n)
{
    if (n < 2) return false;
    for (int d = 2; d * d <= n; d++)
    {
        if (n % d == 0) return false;
    }
    return true;
}

var nums = new List<int>();
while (Console.ReadLine() is string raw)
{
    string[] parts = raw.Trim().Split(' ', StringSplitOptions.RemoveEmptyEntries);
    if (parts.Length == 0) continue;
    if (parts[0] == "quit") break;

    switch (parts[0])
    {
        case "add" when parts.Length == 2 && int.TryParse(parts[1], out int val):
            nums.Add(val);
            break;
        case "stats":
            if (nums.Count == 0)
            {
                Console.WriteLine("No numbers recorded.");
                break;
            }
            long sum = 0;
            int min = nums[0], max = nums[0], evens = 0;
            foreach (int x in nums)
            {
                sum += x;
                if (x < min) min = x;
                if (x > max) max = x;
                if (x % 2 == 0) evens++;
            }
            Console.WriteLine($"count={nums.Count}, sum={sum}, min={min}, max={max}, evens={evens}");
            break;
        case "primes":
            var found = new List<int>();
            foreach (int x in nums)
            {
                if (IsPrime(x)) found.Add(x);
            }
            Console.WriteLine($"primes ({found.Count}): {string.Join(" ", found)}");
            break;
        default:
            Console.WriteLine($"Unknown command: {raw}");
            break;
    }
}
