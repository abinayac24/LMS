## Learning objectives

By the end of this lesson you will be able to:

- install the .NET 8 SDK on Windows, macOS or Linux from official sources,
- check the installation with `dotnet --version`, `dotnet --list-sdks` and `dotnet --info`,
- set up Visual Studio 2022 or Visual Studio Code with the C# Dev Kit,
- explain what the SDK, the runtime and an IDE each provide.

## What you need

| Component | Purpose | Required? |
|---|---|---|
| .NET SDK | Compiler, `dotnet` CLI, project templates, runtime | Yes |
| An editor or IDE | Writing code with highlighting, completion and debugging | Strongly recommended |
| A terminal | Running `dotnet` commands | Yes (built into every OS) |

The **SDK** (Software Development Kit) contains everything needed to build programs, *including* the runtime. The
**runtime** alone only runs programs that are already built: that is what end users of your software install.
Always install the **SDK** on a development machine.

Use only official sources: the .NET download page at **dot.net** (https://dotnet.microsoft.com/download), the
Microsoft Learn installation guides, your operating system's official package manager, or the Visual Studio
installer. Avoid "free download" sites that repackage installers.

## Installing on Windows

**Option 1: the SDK installer.** Open https://dotnet.microsoft.com/download, choose **.NET 8.0**, and download the
**SDK** installer for Windows **x64** (or **Arm64** on an Arm laptop). Run the `.exe` and accept the defaults.

**Option 2: winget.** Windows 10/11 include the official package manager `winget`. In PowerShell:

```text
winget install Microsoft.DotNet.SDK.8
```

**Option 3: Visual Studio 2022.** The Visual Studio installer installs the SDK as part of the **ASP.NET and web
development** or **.NET desktop development** workloads (see below).

## Installing on macOS

Download the **.NET 8.0 SDK** installer (`.pkg`) for your processor from the download page: **Arm64** for Apple
silicon (M1 or newer), **x64** for older Intel Macs. Open the package and follow the steps. The SDK is installed in
`/usr/local/share/dotnet` and the `dotnet` command is added to your path; open a *new* terminal window afterwards.

## Installing on Linux

Most distributions have .NET in their official repositories or in Microsoft's package repository. Typical commands:

| Distribution | Command |
|---|---|
| Ubuntu 22.04 / 24.04 | `sudo apt-get update && sudo apt-get install -y dotnet-sdk-8.0` |
| Fedora | `sudo dnf install dotnet-sdk-8.0` |
| Other distributions | Follow "Install .NET on Linux" on Microsoft Learn, or use the official `dotnet-install.sh` script |

Package names and the recommended source change between distribution releases, so check the Microsoft Learn page for
your exact version before installing.

## Checking the installation

Open a **new** terminal (so it sees the updated path) and run:

```text
dotnet --version
dotnet --list-sdks
dotnet --info
```

`dotnet --version` prints the SDK version that will be used in the current folder, for example `8.0.404`.
`dotnet --list-sdks` lists every installed SDK with its folder; you can have several side by side.
`dotnet --info` prints the SDK, the runtimes, the operating system and the architecture: copy this output when you ask
for help.

If the terminal says `dotnet` is not recognised, close and reopen it; on Windows, sign out and in again. If it still
fails, the SDK folder is not on your `PATH`.

## Choosing an editor

### Visual Studio 2022 (Windows)

A full **IDE** (integrated development environment) with a designer, debugger, profiler and test explorer.
The **Community** edition is free for students, open-source projects and small teams. Install it from
https://visualstudio.microsoft.com and choose these workloads in the installer:

- **.NET desktop development** (console, WPF, Windows Forms),
- **ASP.NET and web development** (needed in module 16).

To create a console app: *Create a new project* > *Console App* > name it > framework **.NET 8.0**. Press **F5** to
run with the debugger, **Ctrl+F5** to run without it.

(Visual Studio for Mac has been retired; on macOS use VS Code or JetBrains Rider.)

### Visual Studio Code with C# Dev Kit (Windows, macOS, Linux)

A lightweight, free editor. Install VS Code from https://code.visualstudio.com, then open the **Extensions** view
(Ctrl+Shift+X, or Cmd+Shift+X on macOS) and install **C# Dev Kit** from Microsoft. It brings in the **C#** extension
and the **.NET Install Tool** automatically, and adds:

- IntelliSense (completion, parameter hints) and error squiggles,
- a **Solution Explorer** panel,
- running and debugging with F5,
- a test explorer for unit tests.

C# Dev Kit is free for individuals, academia and open-source development; check its licence for commercial use.
Create a project from the Command Palette (*.NET: New Project...*) or from the terminal with the CLI (next lesson)
and then open the folder with *File > Open Folder*.

### Other editors

JetBrains **Rider** is a popular commercial cross-platform IDE (free for non-commercial use). Any text editor plus the
`dotnet` CLI is also enough: everything in this course can be done from the terminal.

## Which should you choose?

| Situation | Suggestion |
|---|---|
| Windows, want everything in one place | Visual Studio 2022 Community |
| macOS or Linux | VS Code + C# Dev Kit, or Rider |
| Low-powered machine | VS Code + C# Dev Kit |
| Learning what happens underneath | Any editor + the `dotnet` CLI |

## Common mistakes

- **Installing the runtime instead of the SDK.** `dotnet new` then fails with "No .NET SDKs were found".
- **Installing the x64 SDK on an Arm Mac** (or the reverse): it may work under emulation but is slower and confusing.
  Pick the installer that matches `uname -m` (arm64 or x86_64).
- **Keeping an old terminal open** after installation: the new `PATH` is not visible to it.
- **Mixing installation methods on Linux** (e.g. Microsoft's repository and the distribution's packages): this can
  produce "A fatal error occurred. The folder [/usr/share/dotnet/host/fxr] does not exist". Use one source.

## Key points

- Developers install the **.NET SDK**; users only need the runtime.
- Check with `dotnet --version` and `dotnet --info` in a new terminal.
- Visual Studio 2022 (Windows) and VS Code + C# Dev Kit (all platforms) are the main official editors.
