"""Small helpers shared by the PHP-101 module files (plain data builders, no logic beyond defaults)."""

PHP = "https://www.php.net/manual/en/"


def C(name, source, output=None, explain="", **kw):
    """A code example. ``source`` is a complete PHP program; ``output`` its exact stdout."""
    d = {"name": name, "source": source, "explain": explain}
    if output is not None:
        d["output"] = output
    d.update(kw)
    return d


def L(title, minutes, body, code=(), after="", links=(), quiz=None, assignment=None):
    d = {"title": title, "minutes": minutes, "body": body, "code": list(code), "links": list(links)}
    if after:
        d["after"] = after
    if quiz:
        d["quiz"] = quiz
    if assignment:
        d["assignment"] = assignment
    return d


def Q(type, q, answer, explain, options=None, code=None):
    d = {"type": type, "q": q, "answer": answer, "explain": explain}
    if options is not None:
        d["options"] = options
    if code is not None:
        d["code"] = code
    return d


def A(title, brief, requirements, rubric, hints, solution, starter=None):
    assert sum(p for _, p in rubric) == 100, f"rubric of {title} must total 100"
    d = {"title": title, "brief": brief, "requirements": requirements, "rubric": rubric,
         "hints": hints, "solution": solution}
    if starter:
        d["starter"] = starter
    return d


def MOD(title, description, concepts, practice, quiz_lesson, assignment_lesson,
        concepts_title="Concepts", concepts_desc=""):
    """Standard module shape: Concepts (2-4 lessons), Practice (1), Assessment (quiz + assignment)."""
    return {
        "title": title,
        "description": description,
        "sections": [
            {"title": concepts_title, "description": concepts_desc or f"Core ideas of {title.lower()}.",
             "lessons": list(concepts)},
            {"title": "Practice", "description": "Graded exercises with debugging tasks and solutions.",
             "lessons": [practice]},
            {"title": "Assessment", "description": "Knowledge check and a graded assignment.",
             "lessons": [quiz_lesson, assignment_lesson]},
        ],
    }


# Verified documentation links (each checked with curl, HTTP 200). Use ONLY these.
def doc(page, title):
    return (PHP + page, title + " (PHP Manual)")


D = {
    "manual": doc("", "PHP Manual"),
    "install": doc("install.php", "Installation and Configuration"),
    "install_win": doc("install.windows.php", "Installation on Windows systems"),
    "install_mac": doc("install.macosx.php", "Installation on macOS"),
    "install_unix": doc("install.unix.php", "Installation on Unix systems"),
    "webserver": doc("features.commandline.webserver.php", "Built-in web server"),
    "cli": doc("features.commandline.php", "Using PHP from the command line"),
    "downloads": ("https://www.php.net/downloads.php", "Downloads (php.net)"),
    "win_download": ("https://windows.php.net/download/", "PHP for Windows downloads (windows.php.net)"),
    "composer_intro": ("https://getcomposer.org/doc/00-intro.md", "Introduction (Composer documentation)"),
    "composer_basic": ("https://getcomposer.org/doc/01-basic-usage.md", "Basic usage (Composer documentation)"),
    "composer_schema": ("https://getcomposer.org/doc/04-schema.md", "The composer.json schema (Composer documentation)"),
    "composer_download": ("https://getcomposer.org/download/", "Download Composer (getcomposer.org)"),
    "syntax": doc("language.basic-syntax.php", "Basic syntax"),
    "variables": doc("language.variables.basics.php", "Variables: basics"),
    "scope": doc("language.variables.scope.php", "Variable scope"),
    "constants": doc("language.constants.php", "Constants"),
    "types": doc("language.types.php", "Types"),
    "juggling": doc("language.types.type-juggling.php", "Type juggling"),
    "comparisons": doc("types.comparisons.php", "PHP type comparison tables"),
    "declarations": doc("language.types.declarations.php", "Type declarations"),
    "null": doc("language.types.null.php", "NULL"),
    "operators": doc("language.operators.php", "Operators"),
    "precedence": doc("language.operators.precedence.php", "Operator precedence"),
    "comparison_ops": doc("language.operators.comparison.php", "Comparison operators"),
    "arithmetic": doc("language.operators.arithmetic.php", "Arithmetic operators"),
    "control": doc("language.control-structures.php", "Control structures"),
    "match": doc("control-structures.match.php", "match"),
    "foreach": doc("control-structures.foreach.php", "foreach"),
    "functions": doc("language.functions.php", "Functions"),
    "arguments": doc("functions.arguments.php", "Function arguments"),
    "anonymous": doc("functions.anonymous.php", "Anonymous functions"),
    "arrow": doc("functions.arrow.php", "Arrow functions"),
    "arrays": doc("language.types.array.php", "Arrays"),
    "array_funcs": doc("ref.array.php", "Array functions"),
    "sorting": doc("array.sorting.php", "Sorting arrays"),
    "array_map": doc("function.array-map.php", "array_map"),
    "usort": doc("function.usort.php", "usort"),
    "strings": doc("language.types.string.php", "Strings"),
    "string_funcs": doc("ref.strings.php", "String functions"),
    "sprintf": doc("function.sprintf.php", "sprintf"),
    "mbstring": doc("ref.mbstring.php", "Multibyte string functions"),
    "preg_match": doc("function.preg-match.php", "preg_match"),
    "pcre_syntax": doc("reference.pcre.pattern.syntax.php", "PCRE pattern syntax"),
    "forms": doc("tutorial.forms.php", "Dealing with Forms"),
    "external": doc("language.variables.external.php", "Variables from external sources"),
    "server": doc("reserved.variables.server.php", "$_SERVER"),
    "post": doc("reserved.variables.post.php", "$_POST"),
    "get": doc("reserved.variables.get.php", "$_GET"),
    "filter": doc("book.filter.php", "Data Filtering"),
    "filter_var": doc("function.filter-var.php", "filter_var"),
    "session": doc("book.session.php", "Session Handling"),
    "session_security": doc("session.security.php", "Session security"),
    "session_regen": doc("function.session-regenerate-id.php", "session_regenerate_id"),
    "setcookie": doc("function.setcookie.php", "setcookie"),
    "header": doc("function.header.php", "header"),
    "filesystem": doc("book.filesystem.php", "Filesystem"),
    "file_put": doc("function.file-put-contents.php", "file_put_contents"),
    "fgetcsv": doc("function.fgetcsv.php", "fgetcsv"),
    "splfile": doc("class.splfileobject.php", "SplFileObject"),
    "oop": doc("language.oop5.php", "Classes and Objects"),
    "oop_basic": doc("language.oop5.basic.php", "The basics of classes"),
    "constructors": doc("language.oop5.decon.php", "Constructors and destructors"),
    "visibility": doc("language.oop5.visibility.php", "Visibility"),
    "static": doc("language.oop5.static.php", "Static keyword"),
    "magic": doc("language.oop5.magic.php", "Magic methods"),
    "inheritance": doc("language.oop5.inheritance.php", "Object inheritance"),
    "abstract": doc("language.oop5.abstract.php", "Class abstraction"),
    "interfaces": doc("language.oop5.interfaces.php", "Object interfaces"),
    "traits": doc("language.oop5.traits.php", "Traits"),
    "enums": doc("language.enumerations.php", "Enumerations"),
    "namespaces": doc("language.namespaces.php", "Namespaces"),
    "autoload": doc("language.oop5.autoload.php", "Autoloading classes"),
    "spl_autoload": doc("function.spl-autoload-register.php", "spl_autoload_register"),
    "exceptions": doc("class.exception.php", "Exception class"),
    "throwable": doc("class.throwable.php", "Throwable"),
    "spl_exceptions": doc("spl.exceptions.php", "SPL exceptions"),
    "pdo": doc("book.pdo.php", "PHP Data Objects"),
    "pdo_conn": doc("pdo.connections.php", "Connections and connection management"),
    "pdo_prepared": doc("pdo.prepared-statements.php", "Prepared statements and stored procedures"),
    "pdo_tx": doc("pdo.transactions.php", "Transactions and auto-commit"),
    "pdo_mysql": doc("ref.pdo-mysql.php", "MySQL PDO driver"),
    "pdo_sqlite": doc("ref.pdo-sqlite.php", "SQLite PDO driver"),
    "password_hash": doc("function.password-hash.php", "password_hash"),
    "password_verify": doc("function.password-verify.php", "password_verify"),
    "faq_passwords": doc("faq.passwords.php", "Safe password hashing"),
    "random_bytes": doc("function.random-bytes.php", "random_bytes"),
    "hash_equals": doc("function.hash-equals.php", "hash_equals"),
    "htmlspecialchars": doc("function.htmlspecialchars.php", "htmlspecialchars"),
    "security": doc("security.php", "Security"),
    "json": doc("book.json.php", "JSON"),
    "json_encode": doc("function.json-encode.php", "json_encode"),
    "json_decode": doc("function.json-decode.php", "json_decode"),
    "generators": doc("language.generators.php", "Generators"),
    "attributes": doc("language.attributes.php", "Attributes"),
    "owasp_csrf": ("https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html",
                   "Cross-Site Request Forgery Prevention Cheat Sheet (OWASP)"),
    "owasp_sqli": ("https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html",
                   "SQL Injection Prevention Cheat Sheet (OWASP)"),
    "owasp_xss": ("https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html",
                  "Cross Site Scripting Prevention Cheat Sheet (OWASP)"),
    "owasp_passwords": ("https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html",
                        "Password Storage Cheat Sheet (OWASP)"),
    "owasp_session": ("https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html",
                      "Session Management Cheat Sheet (OWASP)"),
    "owasp_rest": ("https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html",
                   "REST Security Cheat Sheet (OWASP)"),
    "psr4": ("https://www.php-fig.org/psr/psr-4/", "PSR-4: Autoloader (PHP-FIG)"),
    "psr12": ("https://www.php-fig.org/psr/psr-12/", "PSR-12: Extended Coding Style (PHP-FIG)"),
    "mysql_ref": ("https://dev.mysql.com/doc/refman/8.0/en/", "MySQL 8.0 Reference Manual (Oracle)"),
    "xampp": ("https://www.apachefriends.org/", "XAMPP (Apache Friends)"),
    "laragon": ("https://laragon.org/", "Laragon"),
    "mdn_methods": ("https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods", "HTTP request methods (MDN)"),
    "mdn_status": ("https://developer.mozilla.org/en-US/docs/Web/HTTP/Status", "HTTP response status codes (MDN)"),
    "mdn_cookies": ("https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies", "Using HTTP cookies (MDN)"),
    "phpunit": ("https://phpunit.de/", "PHPUnit"),
}

# YouTube videos confirmed via oEmbed (title | channel).
V = {
    "brocode": ("https://www.youtube.com/watch?v=zZ6vybT1HQs", "Video: PHP Full Course for free (Bro Code)"),
    "fcc": ("https://www.youtube.com/watch?v=OK_JCtrrv-c", "Video: PHP Programming Language Tutorial - Full Course (freeCodeCamp.org)"),
    "traversy_beginners": ("https://www.youtube.com/watch?v=BUCiSSyIGGU", "Video: PHP For Beginners | 3+ Hour Crash Course (Traversy Media)"),
    "traversy_oop": ("https://www.youtube.com/watch?v=FhbP6bF21Cs", "Video: PHP Front To Back [Part 20] - OOP (Traversy Media)"),
    "traversy_pdo": ("https://www.youtube.com/watch?v=kEW6f7Pilc4", "Video: PDO Crash Course (PHP) (Traversy Media)"),
    "traversy_rest": ("https://www.youtube.com/watch?v=Q-BpqyOT3a8", "Video: What Is A RESTful API? Explanation of REST & HTTP (Traversy Media)"),
    "traversy_restapi": ("https://www.youtube.com/watch?v=OEWXbpUMODk", "Video: PHP REST API From Scratch [1] - Database & Read (Traversy Media)"),
}


def links(*keys):
    """Resolve keys from D (docs) and V (videos) into (url, title) tuples."""
    return [D[k] if k in D else V[k] for k in keys]
