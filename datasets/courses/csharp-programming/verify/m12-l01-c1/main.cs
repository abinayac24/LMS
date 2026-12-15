Console.WriteLine($"Max(3, 9) = {MaxOf(3, 9)}, Max(\"pear\", \"apple\") = {MaxOf("pear", "apple")}");
Console.WriteLine($"Index of 20: {IndexOf([10, 20, 30], 20)}");

var ok = Result<int>.Ok(42);
var err = Result<int>.Fail("not found");
Console.WriteLine($"ok={ok.IsSuccess}:{ok.Value}, err={err.IsSuccess}:{err.Error}");

static T MaxOf<T>(T a, T b) where T : IComparable<T>
    => a.CompareTo(b) >= 0 ? a : b;

static int IndexOf<T>(IReadOnlyList<T> items, T target)
{
    var cmp = EqualityComparer<T>.Default;
    for (int i = 0; i < items.Count; i++)
    {
        if (cmp.Equals(items[i], target)) return i;
    }
    return -1;
}

public sealed class Result<T>
{
    public bool IsSuccess { get; }
    public T? Value { get; }
    public string? Error { get; }
    private Result(bool ok, T? val, string? err) { IsSuccess = ok; Value = val; Error = err; }
    public static Result<T> Ok(T value) => new(true, value, null);
    public static Result<T> Fail(string error) => new(false, default, error);
}
