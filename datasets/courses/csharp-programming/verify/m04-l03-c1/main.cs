double Mean(params double[] values)
{
    if (values.Length == 0) return 0.0;
    double sum = 0;
    foreach (double v in values) sum += v;
    return sum / values.Length;
}

bool TryParsePositive(string raw, out int value)
{
    if (int.TryParse(raw, out value) && value > 0) return true;
    value = 0;
    return false;
}

int DigitSum(int n) => n < 10 ? n : (n % 10) + DigitSum(n / 10);

bool IsPalindrome(string s, int l, int r)
{
    if (l >= r) return true;
    return s[l] == s[r] && IsPalindrome(s, l + 1, r - 1);
}

int BinarySearch(int[] sorted, int target, int lo, int hi)
{
    if (lo > hi) return -1;
    int mid = lo + (hi - lo) / 2;
    if (sorted[mid] == target) return mid;
    return sorted[mid] < target
        ? BinarySearch(sorted, target, mid + 1, hi)
        : BinarySearch(sorted, target, lo, mid - 1);
}

Console.WriteLine($"Mean: {Mean(10, 20, 30)}, Empty: {Mean()}");
Console.WriteLine($"TryParsePositive('42'): {TryParsePositive("42", out int p)} ({p}), ('-3'): {TryParsePositive("-3", out _)}");
Console.WriteLine($"DigitSum(90417) = {DigitSum(90417)}");
Console.WriteLine($"Palindrome 'radar': {IsPalindrome("radar", 0, 4)}, 'hello': {IsPalindrome("hello", 0, 4)}");
int[] arr = [3, 7, 12, 18, 25, 31];
Console.WriteLine($"Search 18: {BinarySearch(arr, 18, 0, arr.Length - 1)}, 9: {BinarySearch(arr, 9, 0, arr.Length - 1)}");
