## Learning objectives

By the end of this lesson you will be able to:

- install Go with the official installer on Windows, macOS or Linux,
- verify the installation with `go version` and `go env`,
- explain the difference between the old GOPATH workspace and Go modules,
- configure Visual Studio Code with the official Go extension,
- create a module with `go mod init`.

## Downloading Go

Always download Go from the official site **go.dev/dl**. It provides an installer for each operating system.
Avoid random third-party bundles; they may be outdated or modified.

### Windows

1. Download the `.msi` file for your architecture (most PCs: `windows-amd64`; Snapdragon laptops: `windows-arm64`).
2. Run it and accept the defaults. Go is installed under `C:\Program Files\Go`, and the installer adds
   `C:\Program Files\Go\bin` to your `PATH`.
3. **Close and reopen** every terminal (PowerShell, Command Prompt, VS Code) so it picks up the new `PATH`.

### macOS

1. Download the `.pkg` file (`darwin-arm64` for Apple Silicon M1/M2/M3, `darwin-amd64` for Intel Macs).
2. Open it and follow the installer. Go goes to `/usr/local/go`, and `/usr/local/go/bin` is added to your `PATH`.
3. Open a new Terminal window.

### Linux

1. Download the `.tar.gz` archive (usually `linux-amd64`).
2. Remove any previous installation and extract the archive into `/usr/local`:

```text
sudo rm -rf /usr/local/go
sudo tar -C /usr/local -xzf go1.22.x.linux-amd64.tar.gz
```

3. Add Go to your `PATH` by appending this line to `~/.profile` (or `~/.bashrc`/`~/.zshrc`), then open a new shell:

```text
export PATH=$PATH:/usr/local/go/bin
```

Distribution packages (`apt install golang`) often lag several versions behind, so the official archive is preferred.

## Verifying the installation

```text
$ go version
go version go1.22.5 linux/amd64
```

Your version number and platform will differ. If you see "command not found" or "'go' is not recognized",
your `PATH` is not set: reopen the terminal, and on Linux check the `export` line.

`go env` prints the toolchain's configuration. Useful variables:

| Variable | Meaning |
|---|---|
| `GOROOT` | Where Go itself is installed. You almost never change it. |
| `GOPATH` | A per-user directory (default `~/go` or `%USERPROFILE%\go`) holding the module download cache and installed tools. |
| `GOBIN` | Where `go install` puts executables (default `$GOPATH/bin`). Add it to `PATH` to run installed tools. |
| `GOOS`, `GOARCH` | Target operating system and CPU for builds. |
| `GOPROXY` | Where modules are downloaded from (default `proxy.golang.org`). |

## GOPATH versus modules

Before Go 1.11 every project had to live inside one workspace directory, `$GOPATH/src/...`, and there was no
built-in way to record which versions of dependencies a project used. That is the **GOPATH mode** you may still
see in old blog posts.

Since Go 1.11 (and by default since 1.16) Go uses **modules**. A module is a directory tree with a `go.mod` file
at its root. It can live **anywhere** on your disk. `go.mod` names the module and records its Go version and
dependencies; `go.sum` records cryptographic checksums of those dependencies.

| | GOPATH mode (legacy) | Modules (current) |
|---|---|---|
| Project location | must be under `$GOPATH/src` | anywhere |
| Dependency versions | not recorded | recorded in `go.mod` |
| Reproducible builds | no | yes (`go.sum`) |
| Use today? | only for maintaining very old code | always |

GOPATH still exists as a cache location, but you no longer put your code there.

## Creating your first module

```text
mkdir hello
cd hello
go mod init example.com/hello
```

The argument is the **module path**. For code you will publish, use its repository location
(for example `github.com/yourname/hello`); for local experiments any name such as `example` works. The command
writes `go.mod`:

```text
module example.com/hello

go 1.22
```

## Visual Studio Code setup

1. Install VS Code from code.visualstudio.com.
2. Open the Extensions view, search for **Go** and install the extension published by the **Go Team at Google**.
3. Open your `hello` folder. When the extension asks to install tools (notably `gopls`, the Go language
   server, and `dlv`, the debugger), accept. You can also run the command "Go: Install/Update Tools".
4. You now get autocompletion, inline errors, go-to-definition, formatting on save and debugging.

Other good editors: GoLand (JetBrains, commercial), Vim/Neovim and Emacs with `gopls`.

## Common mistakes

- **Not reopening the terminal after installation**, so `go` is not found.
- **Installing an old distribution package** on Linux and then wondering why newer features do not compile.
- **Creating code inside `$GOPATH/src` and following GOPATH-era tutorials.** Use modules.
- **Forgetting `go mod init`.** Without `go.mod`, commands such as `go build` in a multi-file project fail with
  "go: cannot find main module".
- **Two Go installations on `PATH`.** `go version` shows which one wins; remove the other.
