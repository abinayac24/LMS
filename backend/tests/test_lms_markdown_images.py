"""Unit tests for Markdown image references in course packages (no database)."""

import pytest
from app.modules.lms.markdown_images import (
    FILE_SCHEME,
    ImageRefError,
    base_dir_of,
    check_body_images,
    iter_image_refs,
    resolve_image_path,
    rewrite_images,
)
from app.modules.lms.services.zip_reader import ZipLimits

LIMITS = ZipLimits()


def test_finds_images_but_not_inside_code() -> None:
    text = (
        "Intro ![A](a.png) and `![no](code.png)` text\n"
        "```python\nprint('![x](y.png)')\n```\n"
        "~~~\n![fenced](f.png)\n~~~\n"
        '![B](<b c.png> "Title")\n'
        "![C]( ../c.jpg )\n"
    )
    dests = [r.dest for r in iter_image_refs(text)]
    assert dests == ["a.png", "b c.png", "../c.jpg"]


def test_a_closing_fence_must_match_and_an_unclosed_fence_hides_the_rest() -> None:
    assert [r.dest for r in iter_image_refs("````\n```\n![x](a.png)\n````\n![y](b.png)\n")] == [
        "b.png"
    ]
    assert list(iter_image_refs("```\n![x](a.png)\n")) == []


@pytest.mark.parametrize(
    ("dest", "code"),
    [
        ("https://example.com/a.png", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("http://example.com/a.png", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("//example.com/a.png", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("data:image/png;base64,AAAA", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("javascript:alert(1)", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("file:///etc/passwd", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("lms-file:00000000-0000-0000-0000-000000000000", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("/files/a.png", "IMAGE_PATH_INVALID"),
        ("C:/a.png", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("..\\a.png", "IMAGE_PATH_INVALID"),
        ("../../../a.png", "IMAGE_PATH_OUTSIDE_PACKAGE"),
        ("../../../../a.png", "IMAGE_PATH_OUTSIDE_PACKAGE"),
        ("a//b.png", "IMAGE_PATH_INVALID"),
        ("a b.png", "IMAGE_PATH_INVALID"),
        ("a%2e%2e/b.png", "IMAGE_PATH_INVALID"),
        ("a.png?x=1", "IMAGE_PATH_INVALID"),
        ("a.png#frag", "IMAGE_PATH_INVALID"),
        ("diagram.svg", "IMAGE_TYPE_NOT_ALLOWED"),
        ("photo.bmp", "IMAGE_TYPE_NOT_ALLOWED"),
        ("guide.pdf", "IMAGE_TYPE_NOT_ALLOWED"),
        ("noextension", "IMAGE_TYPE_NOT_ALLOWED"),
    ],
)
def test_unsafe_or_unsupported_references_are_rejected(dest: str, code: str) -> None:
    with pytest.raises(ImageRefError) as info:
        resolve_image_path(dest, "lessons/m1", LIMITS)
    assert info.value.code == code


def test_relative_paths_resolve_against_the_body_file_folder() -> None:
    assert resolve_image_path("../../files/img/a.png", "lessons/m1", LIMITS) == "files/img/a.png"
    assert resolve_image_path("./pic.JPG", "lessons", LIMITS) == "lessons/pic.JPG"
    assert resolve_image_path("files/a.webp", "", LIMITS) == "files/a.webp"
    for ext in ("png", "jpg", "jpeg", "gif", "webp"):
        assert resolve_image_path(f"x.{ext}", "", LIMITS) == f"x.{ext}"
    assert base_dir_of("lessons/m1/l1.md") == "lessons/m1"
    assert base_dir_of("l1.md") == "" and base_dir_of(None) == ""


def test_check_requires_the_image_to_be_a_declared_resource() -> None:
    body = "![ok](../files/a.png)\n![other](../files/b.png)\n"
    issues = check_body_images(body, "lessons", {"files/a.png"}, LIMITS, "lessons/l1.md")
    assert [i.code for i in issues] == ["IMAGE_NOT_DECLARED"]
    assert check_body_images(body, "lessons", {"files/a.png", "files/b.png"}, LIMITS, "x") == []
    # the match is case-insensitive like every package path
    assert check_body_images("![a](Files/A.PNG)", "", {"files/a.png"}, LIMITS, "x") == []


def test_rewrite_keeps_alt_title_and_surrounding_text() -> None:
    text = (
        'Before ![Alt text](pic.png "A title") after\n```\n![keep](pic.png)\n```\n![B](<pic.png>)\n'
    )
    out = rewrite_images(text, lambda ref: f"{FILE_SCHEME}ID")
    assert out == (
        'Before ![Alt text](lms-file:ID "A title") after\n```\n![keep](pic.png)\n```\n![B](lms-file:ID)\n'
    )


def test_text_without_images_is_returned_unchanged() -> None:
    text = "# Title\n\nNo images [link](https://example.com) here.\r\n"
    assert rewrite_images(text, lambda ref: "x") == text
