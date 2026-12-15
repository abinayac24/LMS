string[] tests = { "(a[b]{c})", "(]", "((", "x = {1, [2, 3]}", "" };
foreach (string test in tests)
{
    Console.WriteLine($"\"{test}\" -> {IsBalanced(test)}");
}

static bool IsBalanced(string text)
{
    var open = new Stack<char>();
    foreach (char c in text)
    {
        if (c == '(' || c == '[' || c == '{')
        {
            open.Push(c);
        }
        else if (c == ')' || c == ']' || c == '}')
        {
            if (open.Count == 0)
            {
                return false;
            }
            char top = open.Pop();
            if ((c == ')' && top != '(') || (c == ']' && top != '[') || (c == '}' && top != '{'))
            {
                return false;
            }
        }
    }
    return open.Count == 0;
}
