"""HTML -> Markdown conversion and URL hygiene."""

import unittest

from moodle_converter.htmlmd import html_to_markdown
from moodle_converter.limits import Limits
from moodle_converter.media import classify, clean_url, video_reference


def convert(html: str):  # type: ignore[no-untyped-def]
    return html_to_markdown(
        html,
        image=lambda path, alt: f"![{alt}](IMG{path})",
        link_file=lambda path, text: f"{text} (attached file)",
        limits=Limits(),
    )


class HtmlTests(unittest.TestCase):
    def test_blocks_and_inline(self) -> None:
        md = convert("<h2>Intro</h2><p>Hello <strong>world</strong> and <em>you</em>.</p>").markdown
        self.assertEqual(md, "## Intro\n\nHello **world** and *you*.")

    def test_lists(self) -> None:
        md = convert("<ul><li>a</li><li>b<ul><li>c</li></ul></li></ul><ol><li>one</li><li>two</li></ol>").markdown
        self.assertIn("- a", md)
        self.assertIn("- b", md)
        self.assertIn("  - c", md)
        self.assertIn("1. one\n2. two", md)

    def test_table(self) -> None:
        md = convert("<table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table>").markdown
        self.assertEqual(md, "| A | B |\n|---|---|\n| 1 | 2 |")

    def test_code(self) -> None:
        md = convert('<pre class="language-c">int main() { return 0; }</pre><p>Use <code>printf</code>.</p>').markdown
        self.assertIn("```c\nint main() { return 0; }\n```", md)
        self.assertIn("`printf`", md)

    def test_dangerous_content_removed(self) -> None:
        result = convert('<p>x</p><script>alert(1)</script><style>p{}</style><a href="javascript:alert(2)">click</a>')
        self.assertNotIn("alert", result.markdown)
        self.assertIn("click", result.markdown)
        codes = {code for code, _ in result.warnings}
        self.assertIn("HTML_ELEMENT_REMOVED", codes)
        self.assertIn("UNSAFE_LINK_REMOVED", codes)

    def test_no_raw_html_in_output(self) -> None:
        md = convert('<p>a <span style="color:red">b</span> <u>c</u> &lt;tag&gt;</p>').markdown
        self.assertNotIn("<span", md)
        self.assertIn("\\<tag\\>", md)

    def test_markdown_syntax_in_text_is_escaped(self) -> None:
        md = convert("<p>*not bold* [x](y) # not a heading</p><p># also not</p>").markdown
        self.assertIn("\\*not bold\\*", md)
        self.assertIn("\\[x\\](y)", md)
        self.assertIn("\\# also not", md)

    def test_credentials_and_mail_addresses_removed(self) -> None:
        result = convert('<a href="https://x.example/f?token=abc123">file</a> <a href="mailto:a.person@example.invalid">mail me</a>')
        self.assertNotIn("abc123", result.markdown)
        self.assertNotIn("a.person@example.invalid", result.markdown)
        self.assertIn("file", result.markdown)
        self.assertIn("mail me", result.markdown)

    def test_pluginfile_image_and_link(self) -> None:
        result = convert('<p><img src="@@PLUGINFILE@@/my%20diagram.png" alt="A [diagram]"> <a href="@@PLUGINFILE@@/notes.pdf">notes</a></p>')
        self.assertIn("![A (diagram)](IMG/my diagram.png)", result.markdown)
        self.assertIn("notes (attached file)", result.markdown)

    def test_external_image_becomes_link_and_data_uri_dropped(self) -> None:
        result = convert('<img src="https://cdn.example.org/x.png" alt="ext"><img src="data:image/png;base64,AAAA" alt="inline">')
        self.assertIn("[ext](https://cdn.example.org/x.png)", result.markdown)
        self.assertNotIn("data:", result.markdown)
        self.assertNotIn("![", result.markdown)

    def test_embeds_are_returned_not_rendered(self) -> None:
        result = convert('<iframe src="https://www.youtube.com/embed/abcdefghijk"></iframe><video><source src="@@PLUGINFILE@@/v.mp4"></video>')
        self.assertEqual(result.markdown, "")
        self.assertEqual(result.embeds[0].url, "https://www.youtube.com/embed/abcdefghijk")
        self.assertEqual(result.embeds[1].pluginfile, "/v.mp4")

    def test_url_cleaning(self) -> None:
        self.assertEqual(clean_url("https://a.example/p?utm_source=x&q=1").url, "https://a.example/p?q=1")
        self.assertEqual(clean_url("http://a.example/").problem, "INSECURE_LINK")
        self.assertEqual(clean_url("https://u:p@a.example/").problem, "URL_CREDENTIAL_REMOVED")
        self.assertEqual(clean_url("https://a.example/?wstoken=1").problem, "URL_CREDENTIAL_REMOVED")
        self.assertEqual(clean_url("ftp://a.example/").problem, "UNSUPPORTED_SCHEME")
        self.assertEqual(clean_url("https://a b/").problem, "INVALID_URL")

    def test_video_references(self) -> None:
        canonical = "https://www.youtube.com/watch?v=abcdefghijk"
        for url in ("https://youtu.be/abcdefghijk", "https://www.youtube.com/embed/abcdefghijk",
                    "https://www.youtube-nocookie.com/embed/abcdefghijk", "https://m.youtube.com/watch?v=abcdefghijk"):
            self.assertEqual(video_reference(url), ("youtube", canonical))
        self.assertEqual(video_reference("https://player.vimeo.com/video/12345"), ("vimeo", "https://vimeo.com/12345"))
        self.assertIsNone(video_reference("https://example.org/watch?v=abcdefghijk"))

    def test_file_classification(self) -> None:
        self.assertEqual(classify("a.pdf", b"%PDF-1.4")[1], None)
        self.assertEqual(classify("a.pdf", b"PK\x03\x04")[1], "MEDIA_TYPE_MISMATCH")
        self.assertEqual(classify("a.zip", b"PK\x03\x04")[1], "NESTED_ARCHIVE")
        self.assertEqual(classify("a.bin", b"\x1f\x8b\x08")[1], "NESTED_ARCHIVE")
        self.assertEqual(classify("a.c", b"int main(void){}")[1], "FILE_TYPE_NOT_ALLOWED")  # D3 not approved
        self.assertEqual(classify("a.svg", b"<svg/>")[1], "FILE_TYPE_NOT_ALLOWED")
        self.assertEqual(classify("a.docx", b"PK\x03\x04")[1], None)


if __name__ == "__main__":
    unittest.main()
