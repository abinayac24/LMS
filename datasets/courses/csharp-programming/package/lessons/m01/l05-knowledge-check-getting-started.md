## Learning objectives

- Check your understanding of C#, .NET, the SDK, the CLI and the structure of a program.

Answer every question, then compare with the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* What must a developer install to build C# programs?

- A. .NET runtime
- B. .NET SDK
- C. .NET Framework 4.8
- D. Only Visual Studio Code

**Q2.** *(True or false)* C# source code is compiled directly to native machine code by `dotnet build`.

- True
- False

**Q3.** *(Multiple choice (one answer))* Which command creates a new console project in a folder named `Calc`?

- A. dotnet create console Calc
- B. dotnet new console -o Calc
- C. dotnet run console Calc
- D. dotnet build -new Calc

**Q4.** *(Predict the output)* What does this program print?

```csharp
Console.Write("A");
Console.WriteLine("B");
Console.Write("C");
```

**Q5.** *(Multiple choice (several answers))* Which statements about the `.csproj` file are true?

- A. It selects the target framework
- B. It contains the program's statements
- C. It can enable implicit usings and nullable warnings
- D. It is regenerated on every build

**Q6.** *(Fill in the blank)* To pass the arguments `x y` to your program with the CLI you run `dotnet run ___ x y`.

**Q7.** *(Find the bug)* Why does this program not compile?

```csharp
Console.WriteLine("Hi");
console.WriteLine("Bye");
```

**Q8.** *(Short answer)* Explain in one or two sentences the difference between C# and .NET.

**Q9.** *(Multiple choice (one answer))* What is the type returned by `Console.ReadLine()`?

- A. string
- B. string?
- C. char
- D. int

**Q10.** *(True or false)* A project may contain top-level statements in several files.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** B (.NET SDK)  
The SDK contains the compiler, the CLI and the runtime. The runtime alone only runs programs; VS Code is an editor and needs the SDK.

**Q2.** False  
It is compiled to IL in a .dll; the runtime's JIT compiler produces machine code when the program runs.

**Q3.** B (dotnet new console -o Calc)  
`dotnet new <template> -o <folder>` creates a project from a template.

**Q4.** AB on the first line, then C on the second line.  
`Write` adds no line break, `WriteLine` ends the line after B, and C starts the next line.

**Q5.** A (It selects the target framework), C (It can enable implicit usings and nullable warnings)  
The project file holds settings such as TargetFramework, ImplicitUsings and Nullable. Code lives in .cs files; bin/ and obj/ are what gets regenerated.

**Q6.** --  
Everything after `--` is passed to your program instead of being interpreted by dotnet.

**Q7.** `console` must be written `Console`; C# is case-sensitive.  
The compiler reports CS0103: The name 'console' does not exist in the current context.

**Q8.** C# is a programming language; .NET is the platform (runtime, base class library and tools) on which C# programs run.  
Other languages such as F# also target .NET, and the same libraries are available to all of them.

**Q9.** B (string?)  
It returns `string?` because it returns null when no more input is available.

**Q10.** False  
Only one file of a project may contain top-level statements; it becomes the program's entry point.
