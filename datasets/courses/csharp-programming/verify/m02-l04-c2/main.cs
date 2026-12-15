int totalSeconds = 7385;

int hours = totalSeconds / 3600;
int minutes = totalSeconds % 3600 / 60;
int seconds = totalSeconds % 60;

Console.WriteLine($"{totalSeconds} s = {hours} h {minutes} min {seconds} s");
