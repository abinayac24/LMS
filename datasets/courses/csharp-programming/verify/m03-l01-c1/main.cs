int[] scores = [95, 82, 74, 58];
foreach (int s in scores)
{
    string grade = s switch
    {
        >= 90 => "A",
        >= 80 => "B",
        >= 70 => "C",
        >= 60 => "D",
        _ => "F"
    };
    string status = s >= 60 ? "Pass" : "Retake";
    Console.WriteLine($"{s} -> {grade} ({status})");
}

string role = "editor";
switch (role)
{
    case "admin":
    case "editor":
        Console.WriteLine("Write access granted");
        break;
    default:
        Console.WriteLine("Read-only access");
        break;
}
