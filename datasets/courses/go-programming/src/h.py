"""Small helpers that build the COURSE_SPEC dicts for GO-101."""

# Verified links (HTTP 200 checked with curl; videos confirmed with YouTube oEmbed).
D = {
    "install": ("https://go.dev/doc/install", "Download and install Go (go.dev)"),
    "start": ("https://go.dev/doc/tutorial/getting-started", "Tutorial: Get started with Go (go.dev)"),
    "tour": ("https://go.dev/tour/welcome/1", "A Tour of Go (go.dev)"),
    "spec": ("https://go.dev/ref/spec", "The Go Programming Language Specification (go.dev)"),
    "effective": ("https://go.dev/doc/effective_go", "Effective Go (go.dev)"),
    "code": ("https://go.dev/doc/code", "How to Write Go Code (go.dev)"),
    "slices_intro": ("https://go.dev/blog/slices-intro", "Go Slices: usage and internals (Go blog)"),
    "maps_blog": ("https://go.dev/blog/maps", "Go maps in action (Go blog)"),
    "create_module": ("https://go.dev/doc/tutorial/create-module", "Tutorial: Create a Go module (go.dev)"),
    "call_module": ("https://go.dev/doc/tutorial/call-module-code", "Tutorial: Call your code from another module (go.dev)"),
    "modref": ("https://go.dev/ref/mod", "Go Modules Reference (go.dev)"),
    "deps": ("https://go.dev/doc/modules/managing-dependencies", "Managing dependencies (go.dev)"),
    "using_modules": ("https://go.dev/blog/using-go-modules", "Using Go Modules (Go blog)"),
    "gopath": ("https://go.dev/doc/gopath_code", "How to Write Go Code (with GOPATH) (go.dev)"),
    "err_blog": ("https://go.dev/blog/error-handling-and-go", "Error handling and Go (Go blog)"),
    "err113": ("https://go.dev/blog/go1.13-errors", "Working with Errors in Go 1.13 (Go blog)"),
    "handle_errors": ("https://go.dev/doc/tutorial/handle-errors", "Tutorial: Return and handle an error (go.dev)"),
    "defer": ("https://go.dev/blog/defer-panic-and-recover", "Defer, Panic, and Recover (Go blog)"),
    "strings_blog": ("https://go.dev/blog/strings", "Strings, bytes, runes and characters in Go (Go blog)"),
    "constants": ("https://go.dev/blog/constants", "Constants (Go blog)"),
    "decl": ("https://go.dev/blog/declaration-syntax", "Go's Declaration Syntax (Go blog)"),
    "generics": ("https://go.dev/doc/tutorial/generics", "Tutorial: Getting started with generics (go.dev)"),
    "routing": ("https://go.dev/blog/routing-enhancements", "Routing Enhancements for Go 1.22 (Go blog)"),
    "go122": ("https://go.dev/doc/go1.22", "Go 1.22 Release Notes (go.dev)"),
    "race": ("https://go.dev/doc/articles/race_detector", "Data Race Detector (go.dev)"),
    "pipelines": ("https://go.dev/blog/pipelines", "Go Concurrency Patterns: Pipelines and cancellation (Go blog)"),
    "timeouts": ("https://go.dev/blog/go-concurrency-patterns-timing-out-and", "Go Concurrency Patterns: Timing out, moving on (Go blog)"),
    "share": ("https://go.dev/blog/codelab-share", "Share Memory By Communicating (Go blog)"),
    "context_blog": ("https://go.dev/blog/context", "Go Concurrency Patterns: Context (Go blog)"),
    "json_blog": ("https://go.dev/blog/json", "JSON and Go (Go blog)"),
    "add_test": ("https://go.dev/doc/tutorial/add-a-test", "Tutorial: Add a test (go.dev)"),
    "subtests": ("https://go.dev/blog/subtests", "Using Subtests and Sub-benchmarks (Go blog)"),
    "cover": ("https://go.dev/blog/cover", "The cover story (Go blog)"),
    "fuzz": ("https://go.dev/doc/tutorial/fuzz", "Tutorial: Getting started with fuzzing (go.dev)"),
    "comment": ("https://go.dev/doc/comment", "Go Doc Comments (go.dev)"),
    "faq": ("https://go.dev/doc/faq", "Frequently Asked Questions (go.dev)"),
    "review": ("https://go.dev/wiki/CodeReviewComments", "Go Code Review Comments (Go wiki)"),
    "workspaces": ("https://go.dev/doc/tutorial/workspaces", "Tutorial: Getting started with multi-module workspaces (go.dev)"),
    "vscode": ("https://code.visualstudio.com/docs/languages/go", "Go in Visual Studio Code (Visual Studio Code docs)"),
    "cmd_go": ("https://pkg.go.dev/cmd/go", "Command go (pkg.go.dev)"),
    "fmt": ("https://pkg.go.dev/fmt", "Package fmt (pkg.go.dev)"),
    "strings": ("https://pkg.go.dev/strings", "Package strings (pkg.go.dev)"),
    "strconv": ("https://pkg.go.dev/strconv", "Package strconv (pkg.go.dev)"),
    "sort": ("https://pkg.go.dev/sort", "Package sort (pkg.go.dev)"),
    "slices": ("https://pkg.go.dev/slices", "Package slices (pkg.go.dev)"),
    "maps": ("https://pkg.go.dev/maps", "Package maps (pkg.go.dev)"),
    "errors": ("https://pkg.go.dev/errors", "Package errors (pkg.go.dev)"),
    "os": ("https://pkg.go.dev/os", "Package os (pkg.go.dev)"),
    "bufio": ("https://pkg.go.dev/bufio", "Package bufio (pkg.go.dev)"),
    "io": ("https://pkg.go.dev/io", "Package io (pkg.go.dev)"),
    "filepath": ("https://pkg.go.dev/path/filepath", "Package filepath (pkg.go.dev)"),
    "csv": ("https://pkg.go.dev/encoding/csv", "Package csv (pkg.go.dev)"),
    "json": ("https://pkg.go.dev/encoding/json", "Package json (pkg.go.dev)"),
    "http": ("https://pkg.go.dev/net/http", "Package http (pkg.go.dev)"),
    "httptest": ("https://pkg.go.dev/net/http/httptest", "Package httptest (pkg.go.dev)"),
    "testing": ("https://pkg.go.dev/testing", "Package testing (pkg.go.dev)"),
    "sync": ("https://pkg.go.dev/sync", "Package sync (pkg.go.dev)"),
    "atomic": ("https://pkg.go.dev/sync/atomic", "Package atomic (pkg.go.dev)"),
    "context": ("https://pkg.go.dev/context", "Package context (pkg.go.dev)"),
    "time": ("https://pkg.go.dev/time", "Package time (pkg.go.dev)"),
    "slog": ("https://pkg.go.dev/log/slog", "Package slog (pkg.go.dev)"),
    "flag": ("https://pkg.go.dev/flag", "Package flag (pkg.go.dev)"),
    "math": ("https://pkg.go.dev/math", "Package math (pkg.go.dev)"),
    "utf8": ("https://pkg.go.dev/unicode/utf8", "Package utf8 (pkg.go.dev)"),
    "unicode": ("https://pkg.go.dev/unicode", "Package unicode (pkg.go.dev)"),
    # Videos (YouTube oEmbed confirmed: title and channel)
    "v_fcc_course": ("https://www.youtube.com/watch?v=un6ZyFkqFKo", "Video: Go Programming - Golang Course with Bonus Projects (freeCodeCamp.org)"),
    "v_fcc_beginner": ("https://www.youtube.com/watch?v=YS4e4q9oBaU", "Video: Learn Go Programming - Golang Tutorial for Beginners (freeCodeCamp.org)"),
    "v_nana": ("https://www.youtube.com/watch?v=yyUHQIec83I", "Video: Golang Tutorial for Beginners | Full Go Course (TechWorld with Nana)"),
    "v_concurrency": ("https://www.youtube.com/watch?v=f6kdp27TYZs", "Video: Google I/O 2012 - Go Concurrency Patterns (Google for Developers)"),
    "v_adv_concurrency": ("https://www.youtube.com/watch?v=QDDwwePbDtw", "Video: Google I/O 2013 - Advanced Go Concurrency Patterns (Google for Developers)"),
}


def links(*keys):
    return [D[k] for k in keys]


def gofmt_indent(src):
    """Turn leading 4-space indentation units into tabs, as gofmt does."""
    out = []
    for line in src.split("\n"):
        stripped = line.lstrip(" ")
        n = (len(line) - len(stripped)) // 4
        rest = line[n * 4:]
        out.append("\t" * n + rest)
    return "\n".join(out)


def ex(name, source, output, explain="", **kw):
    d = {"name": name, "source": gofmt_indent(source), "output": output, "explain": explain}
    d.update(kw)
    return d


def lesson(title, minutes, body, code=None, after="", link_keys=(), **kw):
    d = {"title": title, "minutes": minutes, "body": body, "code": code or [], "after": after,
         "links": links(*link_keys)}
    d.update(kw)
    return d


def q(type_, text, answer, explain, options=None, code=None):
    d = {"type": type_, "q": text, "answer": answer, "explain": explain}
    if options is not None:
        d["options"] = options
    if code is not None:
        d["code"] = code
    return d


def quiz_lesson(title, intro, questions, link_keys=()):
    body = "## Learning objectives\n\n" + intro.strip() + "\n\nAnswer every question on paper or in a scratch file first; the answer key with explanations is at the end.\n"
    return {"title": title, "minutes": 25, "body": body, "quiz": questions, "links": links(*link_keys)}


def assignment_lesson(title, intro, assignment, minutes=90, link_keys=()):
    body = "## Learning objectives\n\n" + intro.strip() + "\n"
    return {"title": title, "minutes": minutes, "body": body, "assignment": assignment, "links": links(*link_keys)}


def module(title, description, concepts, practice, assessment, concepts_title="Concepts"):
    return {"title": title, "description": description, "sections": [
        {"title": concepts_title, "description": "Explanations with complete, runnable examples.", "lessons": concepts},
        {"title": "Practice", "description": "Graded exercises, a debugging task and a real-world scenario with solutions.", "lessons": practice},
        {"title": "Assessment", "description": "Quiz with answer key and an assignment with a rubric and reference solution.", "lessons": assessment},
    ]}
