"""Every external link used by the course. Each URL was checked with curl (HTTP 200) and each video
with YouTube oEmbed before being added. Lessons pick entries from here; nothing else adds URLs."""

CPPREF = "https://en.cppreference.com/w/cpp/"


def ref(path, title):
    return (CPPREF + path, f"{title} (cppreference.com)")


R = {
    "types": ref("language/types", "Fundamental types"),
    "precedence": ref("language/operator_precedence", "C++ operator precedence"),
    "arith": ref("language/operator_arithmetic", "Arithmetic operators"),
    "implicit": ref("language/implicit_conversion", "Implicit conversions"),
    "if": ref("language/if", "if statement"),
    "switch": ref("language/switch", "switch statement"),
    "for": ref("language/for", "for loop"),
    "while": ref("language/while", "while loop"),
    "rangefor": ref("language/range-for", "Range-based for loop"),
    "functions": ref("language/functions", "Functions"),
    "overload": ref("language/overload_resolution", "Overload resolution"),
    "defargs": ref("language/default_arguments", "Default arguments"),
    "vector": ref("container/vector", "std::vector"),
    "array": ref("container/array", "std::array"),
    "string": ref("string/basic_string", "std::basic_string"),
    "string_view": ref("string/basic_string_view", "std::basic_string_view"),
    "reference": ref("language/reference", "Reference declaration"),
    "pointer": ref("language/pointer", "Pointer declaration"),
    "new": ref("language/new", "new expression"),
    "classes": ref("language/classes", "Classes"),
    "constructor": ref("language/constructor", "Constructors and member initializer lists"),
    "destructor": ref("language/destructor", "Destructors"),
    "access": ref("language/access", "Access specifiers"),
    "derived": ref("language/derived_class", "Derived classes"),
    "virtual": ref("language/virtual", "virtual function specifier"),
    "abstract": ref("language/abstract_class", "Abstract class"),
    "operators": ref("language/operators", "Operator overloading"),
    "comparison": ref("language/operator_comparison", "Comparison operators"),
    "templates": ref("language/templates", "Templates"),
    "ftemplate": ref("language/function_template", "Function template"),
    "ctemplate": ref("language/class_template", "Class template"),
    "containers": ref("container", "Containers library"),
    "map": ref("container/map", "std::map"),
    "unordered_map": ref("container/unordered_map", "std::unordered_map"),
    "list": ref("container/list", "std::list"),
    "set": ref("container/set", "std::set"),
    "pq": ref("container/priority_queue", "std::priority_queue"),
    "iterator": ref("iterator", "Iterator library"),
    "algorithm": ref("algorithm", "Algorithms library"),
    "lambda": ref("language/lambda", "Lambda expressions"),
    "exceptions": ref("language/exceptions", "Exceptions"),
    "exception": ref("error/exception", "std::exception"),
    "fstream": ref("io/basic_fstream", "std::basic_fstream"),
    "sstream": ref("io/basic_stringstream", "std::basic_stringstream"),
    "manip": ref("io/manip", "Input/output manipulators"),
    "cout": ref("io/cout", "std::cout"),
    "unique_ptr": ref("memory/unique_ptr", "std::unique_ptr"),
    "shared_ptr": ref("memory/shared_ptr", "std::shared_ptr"),
    "move_ctor": ref("language/move_constructor", "Move constructors"),
    "move": ref("utility/move", "std::move"),
    "raii": ref("language/raii", "RAII"),
    "rule3": ref("language/rule_of_three", "The rule of three/five/zero"),
    "cpp11": ref("11", "C++11"),
    "cpp14": ref("14", "C++14"),
    "cpp17": ref("17", "C++17"),
    "cpp20": ref("20", "C++20"),
    "thread": ref("thread/thread", "std::thread"),
    "mutex": ref("thread/mutex", "std::mutex"),
    "async": ref("thread/async", "std::async"),
    "auto": ref("language/auto", "Placeholder type specifiers (auto)"),
    "optional": ref("utility/optional", "std::optional"),
    "variant": ref("utility/variant", "std::variant"),
    "sbinding": ref("language/structured_binding", "Structured binding declaration"),
    "ranges": ref("ranges", "Ranges library"),
    "concepts": ref("language/constraints", "Constraints and concepts"),
    "assert": ref("error/assert", "assert"),
    "enum": ref("language/enum", "Enumeration declaration"),
    "namespace": ref("language/namespace", "Namespaces"),
    "main": ref("language/main_function", "Main function"),
    "isocpp": ("https://isocpp.org/get-started", "Get Started! (Standard C++ Foundation, isocpp.org)"),
    "guidelines": ("https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines", "C++ Core Guidelines (isocpp.github.io)"),
    "gcc": ("https://gcc.gnu.org/", "GCC, the GNU Compiler Collection (gcc.gnu.org)"),
    "gccwarn": ("https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html", "GCC warning options (gcc.gnu.org)"),
    "clang": ("https://clang.llvm.org/", "Clang: a C language family frontend for LLVM (llvm.org)"),
    "msys2": ("https://www.msys2.org/", "MSYS2 (msys2.org)"),
    "vscode_cpp": ("https://code.visualstudio.com/docs/languages/cpp", "C/C++ for Visual Studio Code (code.visualstudio.com)"),
    "vscode_mingw": ("https://code.visualstudio.com/docs/cpp/config-mingw", "Using GCC with MinGW in VS Code (code.visualstudio.com)"),
    "vscode_linux": ("https://code.visualstudio.com/docs/cpp/config-linux", "Using C++ on Linux in VS Code (code.visualstudio.com)"),
    "vscode_mac": ("https://code.visualstudio.com/docs/cpp/config-clang-mac", "Using Clang in VS Code on macOS (code.visualstudio.com)"),
    "msvc_install": ("https://learn.microsoft.com/en-us/cpp/build/vscpp-step-0-installation", "Install C and C++ support in Visual Studio (Microsoft Learn)"),
    "msvc_ref": ("https://learn.microsoft.com/en-us/cpp/cpp/cpp-language-reference", "C++ language reference (Microsoft Learn)"),
    "msvc_stdlib": ("https://learn.microsoft.com/en-us/cpp/standard-library/cpp-standard-library-reference", "C++ Standard Library reference (Microsoft Learn)"),
    "vs_community": ("https://visualstudio.microsoft.com/vs/community/", "Visual Studio Community (visualstudio.microsoft.com)"),
    "cmake": ("https://cmake.org/cmake/help/latest/guide/tutorial/index.html", "CMake Tutorial (cmake.org)"),
    "xcode": ("https://developer.apple.com/xcode/", "Xcode (Apple Developer)"),
    "gdb": ("https://sourceware.org/gdb/", "GDB: The GNU Project Debugger (sourceware.org)"),
}

YT = "https://www.youtube.com/watch?v="
V = {
    "fcc": (YT + "vLnPwxZdW4Y", "Video: C++ Tutorial for Beginners - Full Course (freeCodeCamp.org)"),
    "bro": (YT + "-TkoO8Z07hI", "Video: C++ Full Course for free (Bro Code)"),
    "mosh": (YT + "ZzaPdXTrSb8", "Video: C++ Tutorial for Beginners - Learn C++ in 1 Hour (Programming with Mosh)"),
    "smart": (YT + "YokY6HzLkXs", "Video: Back to Basics: C++ Smart Pointers - David Olsen - CppCon 2022 (CppCon)"),
    "raii": (YT + "07rJOzFRs6M", "Video: Back to Basics: Smart Pointers and RAII - Inbal Levi - CppCon 2021 (CppCon)"),
    "move": (YT + "Bt3zcJZIalk", "Video: Back to Basics: Move Semantics - Nicolai Josuttis - CppCon 2021 (CppCon)"),
    "conc": (YT + "8rEGu20Uw4g", "Video: Back to Basics: C++ Concurrency - David Olsen - CppCon 2023 (CppCon)"),
    "lambda": (YT + "ZIPNFcw6V9o", "Video: Back To Basics: Lambda Expressions - Barbara Geller & Ansel Sermersheim - CppCon 2020 (CppCon)"),
    "templates": (YT + "HqsEHG0QJXU", "Video: Back to Basics: Templates in C++ - Nicolai Josuttis - CppCon 2022 (CppCon)"),
}


def links(*keys):
    out = []
    for k in keys:
        out.append(V[k[2:]] if k.startswith("v:") else R[k])
    return out
