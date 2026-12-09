"""Stage 5 (part): Moodle HTML -> CommonMark/GFM, standard library only.

Output is Markdown text only; raw HTML is never emitted (the LMS renderer refuses it anyway).

* kept: headings, paragraphs, line breaks, emphasis, inline code, code blocks (language from the
  class), lists (nested), block quotes, tables (spans flattened), horizontal rules, https/http links;
* images: ``@@PLUGINFILE@@`` images are handed to the caller (bundled + placeholder); external and
  ``data:`` images are not fetched: an external image becomes a link, a data URI is dropped (warned);
* ``@@PLUGINFILE@@`` links to non-image files are handed to the caller (attached as resources);
* ``<iframe>``, ``<video>``, ``<audio>``, ``<source>``, ``<embed>``, ``<object>`` become *embeds*
  returned to the caller (videos become link resources); nothing is embedded in the text;
* dropped with a warning: ``<script>``, ``<style>``, forms, ``javascript:``/``data:`` links, links
  carrying credentials, Moodle internal links (``$@...@$``), and ``mailto:`` addresses (text kept);
* text is escaped so source text cannot turn into Markdown syntax.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import unquote

from .limits import Limits
from .media import clean_url

PLUGINFILE = "@@PLUGINFILE@@/"
# Private-use delimiters for caller placeholders; stripped from all source text first.
PH_OPEN = ""
PH_CLOSE = ""
_PRIVATE = re.compile("[]")

_VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"})
_SKIP_CONTENT = frozenset({"script", "style", "noscript", "template", "head", "title", "select", "textarea", "button", "svg", "math", "object"})
_BLOCK = frozenset(
    {"p", "div", "section", "article", "header", "footer", "main", "aside", "nav", "figure", "figcaption",
     "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "pre", "blockquote", "table", "hr", "dl", "dt",
     "dd", "center", "address", "details", "summary", "iframe", "video", "audio", "form", "fieldset"}
)  # fmt: skip
_EMBED_TAGS = frozenset({"iframe", "video", "audio", "embed", "object"})
_AUTO_CLOSE = {
    "p": _BLOCK,
    "li": frozenset({"li"}),
    "dt": frozenset({"dt", "dd"}),
    "dd": frozenset({"dt", "dd"}),
    "tr": frozenset({"tr"}),
    "td": frozenset({"td", "th", "tr"}),
    "th": frozenset({"td", "th", "tr"}),
}
_BOUNDARY = frozenset({"ul", "ol", "table", "blockquote", "div", "section", "article", "dl"})
_WS = re.compile(r"\s+")
_LANG = re.compile(r"(?:language|lang)-([A-Za-z0-9+#_-]{1,30})|brush:\s*([A-Za-z0-9+#_-]{1,30})")


@dataclass
class Node:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list["Node | str"] = field(default_factory=list)


@dataclass
class Embed:
    tag: str
    url: str | None  # cleaned http(s) URL, or None
    pluginfile: str | None  # decoded "/path/name" inside the activity's file area
    problem: str | None = None


@dataclass
class HtmlResult:
    markdown: str
    embeds: list[Embed] = field(default_factory=list)
    warnings: list[tuple[str, str]] = field(default_factory=list)  # (code, detail)


ImageHook = Callable[[str, str], str | None]  # (pluginfile path, alt) -> markdown or None
LinkFileHook = Callable[[str, str], str | None]  # (pluginfile path, link text) -> inline text or None


class _TreeBuilder(HTMLParser):
    def __init__(self, limits: Limits) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.stack: list[Node] = [self.root]
        self.skip_depth = 0
        self.nodes = 0
        self.limits = limits
        self.truncated = False
        self.dropped: dict[str, int] = {}  # skipped element -> count (script, style, svg, ...)

    def _close_implied(self, tag: str) -> None:
        """HTML's implied end tags, simplified: a new <li> closes the open <li> of the same list, a
        block closes an open <p>, a cell or row closes the open cell/row; never across a container."""
        index = len(self.stack) - 1
        while index > 0:
            open_tag = self.stack[index].tag
            closers = _AUTO_CLOSE.get(open_tag)
            if closers and tag in closers:
                del self.stack[index:]
            elif open_tag in _BOUNDARY:
                return
            index -= 1

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self.skip_depth:
            if tag in _SKIP_CONTENT and tag not in _VOID:
                self.skip_depth += 1
            return
        if tag in _SKIP_CONTENT:
            if tag == "object":
                self._append(Node(tag, {k.lower(): (v or "") for k, v in attrs}), push=False)
            else:
                self.dropped[tag] = self.dropped.get(tag, 0) + 1
            self.skip_depth = 1
            return
        self.nodes += 1
        if self.nodes > self.limits.max_html_nodes:
            self.truncated = True
            return
        self._close_implied(tag)
        node = Node(tag, {k.lower(): (v or "") for k, v in attrs})
        self._append(node, push=tag not in _VOID and len(self.stack) < self.limits.max_html_depth)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self.skip_depth or tag in _SKIP_CONTENT:
            return
        self.nodes += 1
        if self.nodes > self.limits.max_html_nodes:
            self.truncated = True
            return
        self._append(Node(tag, {k.lower(): (v or "") for k, v in attrs}), push=False)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self.skip_depth:
            if tag in _SKIP_CONTENT:
                self.skip_depth -= 1
            return
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data: str) -> None:
        if self.skip_depth or not data:
            return
        self.stack[-1].children.append(_PRIVATE.sub("�", data))

    def _append(self, node: Node, push: bool) -> None:
        self.stack[-1].children.append(node)
        if push:
            self.stack.append(node)


def escape_text(value: str) -> str:
    value = value.replace("\\", "\\\\")
    for ch in "`*_[]<>|":
        value = value.replace(ch, "\\" + ch)
    return value


def _escape_line_start(text: str) -> str:
    """Escape characters that would start a block construct at the beginning of a paragraph."""
    if re.match(r"^(#{1,6}\s|[-+]\s|\d{1,9}[.)]\s|=+\s*$|-{3,}\s*$|~{3,})", text):
        match = re.match(r"^(\d{1,9})([.)])", text)
        if match:
            return match.group(1) + "\\" + text[len(match.group(1)) :]
        return "\\" + text
    return text


class _Renderer:
    def __init__(self, image: ImageHook, link_file: LinkFileHook, limits: Limits) -> None:
        self.image = image
        self.link_file = link_file
        self.limits = limits
        self.embeds: list[Embed] = []
        self.warnings: list[tuple[str, str]] = []

    # ---------------------------------------------------------------- blocks
    def blocks(self, node: Node) -> list[str]:
        out: list[str] = []
        inline: list[Node | str] = []

        def flush() -> None:
            if inline:
                text = self.inline_list(inline).strip()
                if text:
                    out.append(_escape_line_start(text))
                inline.clear()

        for child in node.children:
            if isinstance(child, str) or child.tag not in _BLOCK:
                inline.append(child)
                continue
            flush()
            out.extend(self.block(child))
        flush()
        return [b for b in out if b.strip()]

    def block(self, node: Node) -> list[str]:
        tag = node.tag
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            text = self.inline_list(node.children).strip().replace("\n", " ")
            return [f"{'#' * int(tag[1])} {text}"] if text else []
        if tag == "hr":
            return ["---"]
        if tag == "pre":
            return [self.code_block(node)]
        if tag in ("ul", "ol"):
            rendered = self.list_block(node)
            return [rendered] if rendered else []
        if tag == "blockquote":
            inner = "\n\n".join(self.blocks(node))
            return ["\n".join("> " + line if line else ">" for line in inner.split("\n"))] if inner else []
        if tag == "table":
            rendered = self.table(node)
            return [rendered] if rendered else []
        if tag in _EMBED_TAGS:
            self.embed(node)
            return []
        if tag == "form":
            self.warnings.append(("FORM_REMOVED", "a form was removed"))
            return []
        if tag == "dl":
            return self.blocks(node)
        if tag == "dt":
            text = self.inline_list(node.children).strip()
            return [f"**{text}**"] if text else []
        return self.blocks(node)  # p, div, section, li-outside-list, dd, figure, ...

    def code_block(self, node: Node) -> str:
        raw = self.raw_text(node).strip("\n")
        lang = ""
        for candidate in [node] + [c for c in node.children if isinstance(c, Node) and c.tag == "code"]:
            match = _LANG.search(candidate.attrs.get("class", ""))
            if match:
                lang = (match.group(1) or match.group(2) or "").lower()
                break
        longest = max((len(m) for m in re.findall(r"`+", raw)), default=0)
        fence = "`" * max(3, longest + 1)
        return f"{fence}{lang}\n{raw}\n{fence}"

    def raw_text(self, node: Node) -> str:
        parts: list[str] = []
        for child in node.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag == "br":
                parts.append("\n")
            else:
                parts.append(self.raw_text(child))
                if child.tag in ("p", "div", "li"):
                    parts.append("\n")
        return "".join(parts)

    def list_block(self, node: Node) -> str:
        ordered = node.tag == "ol"
        start = 1
        if ordered and re.fullmatch(r"\d{1,6}", node.attrs.get("start", "")):
            start = int(node.attrs["start"])
        items: list[str] = []
        number = start
        for child in node.children:
            if isinstance(child, str):
                if child.strip():  # stray text inside a list: treat as an item
                    items.append(("%d. " % number if ordered else "- ") + escape_text(_WS.sub(" ", child).strip()))
                    number += 1
                continue
            if child.tag in ("ul", "ol"):
                nested = self.list_block(child)
                if nested:
                    items.append("\n".join("   " + line if line else "" for line in nested.split("\n")))
                continue
            content = self.blocks(child) if child.tag == "li" else self.blocks(Node("#li", children=[child]))
            marker = f"{number}. " if ordered else "- "
            number += 1
            body = "\n\n".join(content) if content else ""
            lines = body.split("\n") if body else [""]
            pad = " " * len(marker)
            items.append(marker + lines[0] + "".join("\n" + (pad + line if line else "") for line in lines[1:]))
        return "\n".join(items).rstrip()

    def table(self, node: Node) -> str:
        rows: list[list[str]] = []

        def collect(current: Node) -> None:
            for child in current.children:
                if not isinstance(child, Node):
                    continue
                if child.tag == "tr":
                    cells = [
                        self.inline_list(c.children).replace("\n", " ").strip()
                        for c in child.children
                        if isinstance(c, Node) and c.tag in ("td", "th")
                    ]
                    if cells:
                        rows.append(cells)
                elif child.tag in ("thead", "tbody", "tfoot"):
                    collect(child)
                elif child.tag == "caption":
                    continue

        collect(node)
        if not rows:
            return ""
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        lines = ["| " + " | ".join(rows[0]) + " |", "|" + "|".join(["---"] * width) + "|"]
        lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        return "\n".join(lines)

    # ---------------------------------------------------------------- inline
    def inline_list(self, children: list["Node | str"]) -> str:
        return "".join(self.inline(c) for c in children)

    def inline(self, node: "Node | str") -> str:
        if isinstance(node, str):
            return escape_text(_WS.sub(" ", node))
        tag = node.tag
        if tag == "br":
            return "\\\n"
        if tag in ("strong", "b"):
            inner = self.inline_list(node.children)
            return f"**{inner.strip()}**" if inner.strip() else inner
        if tag in ("em", "i"):
            inner = self.inline_list(node.children)
            return f"*{inner.strip()}*" if inner.strip() else inner
        if tag in ("code", "kbd", "samp", "tt"):
            raw = _WS.sub(" ", self.raw_text(node))
            if not raw.strip():
                return ""
            longest = max((len(m) for m in re.findall(r"`+", raw)), default=0)
            ticks = "`" * (longest + 1)
            pad = " " if raw.startswith("`") or raw.endswith("`") else ""
            return f"{ticks}{pad}{raw}{pad}{ticks}"
        if tag == "img":
            return self.img(node)
        if tag == "a":
            return self.anchor(node)
        if tag in _EMBED_TAGS:
            self.embed(node)
            return ""
        if tag in ("input", "button", "select", "textarea"):
            return ""
        if tag in _BLOCK:  # a block inside inline content: render compactly
            return " ".join(self.blocks(node))
        return self.inline_list(node.children)

    def img(self, node: Node) -> str:
        src = node.attrs.get("src", "").strip()
        alt = _WS.sub(" ", node.attrs.get("alt", "")).replace("]", ")").replace("[", "(").strip()[:200]
        if src.startswith(PLUGINFILE):
            path = "/" + unquote(src[len(PLUGINFILE) :].split("?", 1)[0])
            replaced = self.image(path, alt)
            if replaced is not None:
                return replaced
            return escape_text(alt)
        if src.lower().startswith("data:"):
            self.warnings.append(("IMAGE_DATA_URI_DROPPED", alt or "image"))
            return escape_text(alt)
        cleaned = clean_url(src, self.limits.max_url_chars)
        if cleaned.url and cleaned.problem in (None, "INSECURE_LINK"):
            self.warnings.append(("IMAGE_EXTERNAL_AS_LINK", cleaned.url))
            return f"[{escape_text(alt or 'image')}]({_md_url(cleaned.url)})"
        self.warnings.append(("IMAGE_REMOVED", cleaned.problem or "invalid source"))
        return escape_text(alt)

    def anchor(self, node: Node) -> str:
        text = self.inline_list(node.children).strip()
        href = node.attrs.get("href", "").strip()
        if not href:
            return text
        if href.startswith(PLUGINFILE):
            path = "/" + unquote(href[len(PLUGINFILE) :].split("?", 1)[0])
            replaced = self.link_file(path, text)
            return replaced if replaced is not None else text
        if "$@" in href and "@$" in href:
            self.warnings.append(("INTERNAL_LINK_REMOVED", href[:80]))
            return text
        lowered = href.lower()
        if lowered.startswith("mailto:"):
            self.warnings.append(("MAILTO_REMOVED", "address withheld"))
            return text
        if lowered.startswith(("javascript:", "data:", "vbscript:", "file:")):
            self.warnings.append(("UNSAFE_LINK_REMOVED", lowered.split(":", 1)[0]))
            return text
        if href.startswith("#"):
            return text
        cleaned = clean_url(href, self.limits.max_url_chars)
        if cleaned.url is None:
            self.warnings.append((cleaned.problem or "INVALID_URL", "link text kept"))
            return text
        if cleaned.problem == "INSECURE_LINK":
            self.warnings.append(("INSECURE_LINK_IN_TEXT", cleaned.url[:120]))
        return f"[{text or escape_text(cleaned.url)}]({_md_url(cleaned.url)})"

    def embed(self, node: Node) -> None:
        sources: list[str] = []
        for key in ("src", "data"):
            if node.attrs.get(key):
                sources.append(node.attrs[key])
        for child in node.children:
            if isinstance(child, Node) and child.tag == "source" and child.attrs.get("src"):
                sources.append(child.attrs["src"])
        if not sources:
            self.warnings.append(("EMBED_WITHOUT_SOURCE", node.tag))
        for src in sources:
            src = src.strip()
            if src.startswith(PLUGINFILE):
                path = "/" + unquote(src[len(PLUGINFILE) :].split("?", 1)[0])
                self.embeds.append(Embed(node.tag, None, path))
                continue
            if src.startswith("//"):
                src = "https:" + src
            cleaned = clean_url(src, self.limits.max_url_chars)
            self.embeds.append(Embed(node.tag, cleaned.url, None, cleaned.problem))


def _md_url(url: str) -> str:
    """A URL safe inside ``(...)``: parentheses and spaces percent-encoded."""
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29").replace("<", "%3C").replace(">", "%3E")


def html_to_markdown(html: str, image: ImageHook, link_file: LinkFileHook, limits: Limits) -> HtmlResult:
    builder = _TreeBuilder(limits)
    builder.feed(html or "")
    builder.close()
    renderer = _Renderer(image, link_file, limits)
    blocks = renderer.blocks(builder.root)
    markdown = "\n\n".join(blocks).strip()
    markdown = re.sub(r"\n{3,}", "\n\n", markdown)
    if builder.truncated:
        renderer.warnings.append(("HTML_TRUNCATED", "the HTML has more elements than the limit"))
    for tag in sorted(builder.dropped):
        renderer.warnings.append(("HTML_ELEMENT_REMOVED", f"{tag} x{builder.dropped[tag]}"))
    return HtmlResult(markdown, renderer.embeds, renderer.warnings)


def plain_to_markdown(value: str) -> str:
    """Moodle FORMAT_PLAIN: escape, keep paragraphs and line breaks."""
    value = _PRIVATE.sub("�", value or "").replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", value) if p.strip()]
    out = []
    for paragraph in paragraphs:
        lines = [escape_text(_WS.sub(" ", line).strip()) for line in paragraph.split("\n")]
        out.append(_escape_line_start("\\\n".join(line for line in lines if line)))
    return "\n\n".join(out)


def to_plain(html: str, limits: Limits) -> str:
    """Readable plain text of an HTML fragment (descriptions, titles)."""
    builder = _TreeBuilder(limits)
    builder.feed(html or "")
    builder.close()
    parts: list[str] = []

    def walk(node: Node) -> None:
        for child in node.children:
            if isinstance(child, str):
                parts.append(child)
            else:
                if child.tag in _BLOCK or child.tag == "br":
                    parts.append(" ")
                walk(child)
                if child.tag in _BLOCK:
                    parts.append(" ")

    walk(builder.root)
    return _WS.sub(" ", "".join(parts)).strip()
