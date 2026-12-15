"""Helpers and verified Microsoft Learn documentation links for CS-101 (.NET 8 / C# 12)."""

MS = "https://learn.microsoft.com/en-us/dotnet/"

LK = {
    "ifelse": (MS + "csharp/language-reference/statements/selection-statements", "Selection statements: if, switch (Microsoft Learn)"),
    "loops": (MS + "csharp/language-reference/statements/iteration-statements", "Iteration statements: for, foreach, while (Microsoft Learn)"),
    "switchexpr": (MS + "csharp/language-reference/operators/switch-expression", "switch expression (C# reference, Microsoft Learn)"),
    "patterns": (MS + "csharp/fundamentals/functional/pattern-matching", "Pattern matching overview (Microsoft Learn)"),
    "methods": (MS + "csharp/methods", "Methods (C# programming guide, Microsoft Learn)"),
    "params": (MS + "csharp/language-reference/keywords/method-parameters", "Method parameters: ref, out, in, params (Microsoft Learn)"),
    "tuples": (MS + "csharp/language-reference/builtin-types/value-tuples", "Tuple types (C# reference, Microsoft Learn)"),
    "strings": (MS + "csharp/programming-guide/strings/", "Strings (C# programming guide, Microsoft Learn)"),
    "stringbuilder": (MS + "api/system.text.stringbuilder", "StringBuilder class (.NET API, Microsoft Learn)"),
    "regex": (MS + "standard/base-types/regular-expressions", ".NET regular expressions (Microsoft Learn)"),
    "classes": (MS + "csharp/fundamentals/types/classes", "Classes (C# fundamentals, Microsoft Learn)"),
    "records": (MS + "csharp/language-reference/builtin-types/record", "Records (C# reference, Microsoft Learn)"),
    "properties": (MS + "csharp/programming-guide/classes-and-structs/properties", "Properties (C# guide, Microsoft Learn)"),
    "structs": (MS + "csharp/language-reference/builtin-types/struct", "Structure types (C# reference, Microsoft Learn)"),
    "enums": (MS + "csharp/language-reference/builtin-types/enum", "Enumeration types (C# reference, Microsoft Learn)"),
    "access": (MS + "csharp/programming-guide/classes-and-structs/access-modifiers", "Access modifiers (Microsoft Learn)"),
    "static": (MS + "csharp/programming-guide/classes-and-structs/static-classes-and-static-class-members", "Static classes and members (Microsoft Learn)"),
    "inheritance": (MS + "csharp/fundamentals/object-oriented/inheritance", "Inheritance in C# (Microsoft Learn)"),
    "poly": (MS + "csharp/fundamentals/object-oriented/polymorphism", "Polymorphism in C# (Microsoft Learn)"),
    "interfaces": (MS + "csharp/fundamentals/types/interfaces", "Interfaces (C# fundamentals, Microsoft Learn)"),
    "exceptions": (MS + "csharp/fundamentals/exceptions/", "Exceptions and exception handling (Microsoft Learn)"),
    "nullable": (MS + "csharp/nullable-references", "Nullable reference types (Microsoft Learn)"),
    "generics": (MS + "csharp/fundamentals/types/generics", "Generic classes and methods (Microsoft Learn)"),
    "constraints": (MS + "csharp/programming-guide/generics/constraints-on-type-parameters", "Constraints on type parameters (Microsoft Learn)"),
    "delegates": (MS + "csharp/programming-guide/delegates/", "Delegates (C# guide, Microsoft Learn)"),
    "events": (MS + "csharp/programming-guide/events/", "Events (C# guide, Microsoft Learn)"),
    "lambdas": (MS + "csharp/language-reference/operators/lambda-expressions", "Lambda expressions (Microsoft Learn)"),
    "linq": (MS + "csharp/linq/", "Language Integrated Query (LINQ) (Microsoft Learn)"),
    "files": (MS + "standard/io/", "File and stream I/O (.NET, Microsoft Learn)"),
    "json": (MS + "standard/serialization/system-text-json/overview", "JSON serialization with System.Text.Json (Microsoft Learn)"),
    "async": (MS + "csharp/asynchronous-programming/", "Asynchronous programming with async and await (Microsoft Learn)"),
    "cancel": (MS + "standard/threading/cancellation-in-managed-threads", "Cancellation in managed threads (Microsoft Learn)"),
    "efcore": ("https://learn.microsoft.com/en-us/ef/core/", "Entity Framework Core overview (Microsoft Learn)"),
    "aspnetcore": ("https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/overview", "Minimal APIs in ASP.NET Core (Microsoft Learn)"),
    "testing": (MS + "core/testing/unit-testing-with-dotnet-test", "Unit testing C# with dotnet test (Microsoft Learn)"),
}


def links(*keys):
    return [LK[k] for k in keys]


def C(name, source, output="@@", explain="", **kw):
    d = {"name": name, "source": source.strip("\n") + "\n", "output": output.strip("\n"), "explain": explain.strip("\n")}
    d.update(kw)
    return d


def L(title, minutes, body, code=(), after="", links=(), quiz=None, assignment=None):
    d = {"title": title, "minutes": minutes, "body": body.strip("\n"), "code": list(code), "links": list(links)}
    if after:
        d["after"] = after.strip("\n")
    if quiz:
        d["quiz"] = quiz
    if assignment:
        d["assignment"] = assignment
    return d


def Q(kind, q, answer, explain, options=None, code=None):
    d = {"type": kind, "q": q.strip("\n"), "answer": answer, "explain": explain.strip("\n")}
    if options is not None:
        d["options"] = options
    if code is not None:
        d["code"] = code.strip("\n")
    return d


def S(title, description, lessons):
    return {"title": title, "description": description, "lessons": lessons}


def M(title, description, sections):
    return {"title": title, "description": description, "sections": sections}
