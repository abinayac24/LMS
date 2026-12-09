"""Stage 3 (part): hardened XML parsing with the standard library only.

``defusedxml`` is NOT used: decision D1 is not approved. Instead, before any parser sees the bytes:

* size is capped;
* the document must be strict UTF-8 without NUL bytes (so a UTF-16/32 document cannot hide markup
  from the byte scan below) and must not declare another encoding;
* any ``<!DOCTYPE``, ``<!ENTITY``, ``<!ELEMENT``, ``<!ATTLIST`` or ``<!NOTATION`` is refused. Moodle
  backups never contain a DTD (HTML inside them is entity-escaped text), and without a DTD expat has
  no entity declarations to expand and no external entity to fetch: this removes XXE and
  "billion laughs" entirely rather than limiting them;
* the parse is incremental and stops beyond a depth or element-count cap.

Any malformed document is a refusal of the whole backup.
"""

import re
import xml.etree.ElementTree as ET
from xml.parsers import expat

from .errors import ConversionRefused
from .limits import Limits

NULL = "$@NULL@$"  # Moodle's marker for a NULL column value
_DECL = re.compile(rb"^\s*<\?xml[^>]*?encoding\s*=\s*[\"']([A-Za-z0-9._-]+)[\"']", re.IGNORECASE)
_FORBIDDEN = (b"<!doctype", b"<!entity", b"<!element", b"<!attlist", b"<!notation")
_CHUNK = 64 * 1024


class _DtdSeen(Exception):
    pass


def _declares_dtd(body: bytes) -> bool | None:
    """Ask expat itself (the parser that will read the document) whether a DTD is declared.

    The byte scan above is deliberately broad: it also matches harmless text such as ``<!DOCTYPE`` inside
    a CDATA section or a comment. When it matches, this probe decides: True = a real declaration
    (refuse), False = the document parses cleanly and declares nothing (the marker was only text, so it
    is accepted), None = expat cannot tell because the document is malformed (refuse, as before).
    Every declaration handler raises at the first declaration, so no entity can ever be expanded here:
    references can only follow a declaration, and the probe stops at that declaration.
    """
    parser = expat.ParserCreate()

    def hit(*_args: object) -> None:
        raise _DtdSeen

    for handler in ("StartDoctypeDeclHandler", "EntityDeclHandler", "ElementDeclHandler",
                    "AttlistDeclHandler", "NotationDeclHandler", "UnparsedEntityDeclHandler",
                    "ExternalEntityRefHandler"):
        setattr(parser, handler, hit)
    try:
        parser.Parse(body, True)
    except _DtdSeen:
        return True
    except expat.ExpatError:
        return None
    return False


def parse_xml(data: bytes, name: str, limits: Limits) -> ET.Element:
    if len(data) > limits.max_xml_bytes:
        raise ConversionRefused("XML_TOO_LARGE", "An XML document is larger than the limit.", name)
    if data.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in data:
        raise ConversionRefused("XML_ENCODING_INVALID", "XML must be UTF-8 (no UTF-16/32, no NUL bytes).", name)
    body = data[3:] if data.startswith(b"\xef\xbb\xbf") else data
    try:
        body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ConversionRefused("XML_ENCODING_INVALID", "XML is not valid UTF-8.", name) from exc
    declared = _DECL.match(body[:400])
    if declared and declared.group(1).lower() not in (b"utf-8", b"utf8"):
        raise ConversionRefused("XML_ENCODING_INVALID", "XML must declare UTF-8.", name)
    lowered = body.lower()
    if any(marker in lowered for marker in _FORBIDDEN) and _declares_dtd(body) is not False:
        raise ConversionRefused(
            "XML_DTD_FORBIDDEN", "Document type and entity declarations are not accepted.", name
        )

    parser = ET.XMLPullParser(events=("start", "end"))
    root: ET.Element | None = None
    depth = 0
    count = 0
    try:
        for offset in range(0, len(body), _CHUNK):
            parser.feed(body[offset : offset + _CHUNK])
            for event, element in parser.read_events():
                if event == "start":
                    depth += 1
                    count += 1
                    if root is None:
                        root = element
                    if depth > limits.max_xml_depth:
                        raise ConversionRefused("XML_TOO_DEEP", "An XML document is nested too deeply.", name)
                    if count > limits.max_xml_elements:
                        raise ConversionRefused("XML_TOO_MANY_ELEMENTS", "An XML document has too many elements.", name)
                else:
                    depth -= 1
        parser.close()
        for _event, _element in parser.read_events():
            pass
    except ET.ParseError as exc:
        raise ConversionRefused("XML_MALFORMED", f"Malformed XML ({exc}).", name) from exc
    if root is None:
        raise ConversionRefused("XML_MALFORMED", "The XML document is empty.", name)
    return root


def text(element: ET.Element | None, tag: str) -> str | None:
    """Text of the direct child ``tag`` (None when missing or Moodle NULL)."""
    if element is None:
        return None
    child = element.find(tag)
    if child is None:
        return None
    value = child.text or ""
    return None if value == NULL else value


def integer(element: ET.Element | None, tag: str) -> int | None:
    value = text(element, tag)
    if value is None:
        return None
    value = value.strip()
    if not re.fullmatch(r"-?\d{1,18}", value):
        return None
    return int(value)


def attr_int(element: ET.Element | None, name: str) -> int | None:
    if element is None:
        return None
    value = (element.get(name) or "").strip()
    return int(value) if re.fullmatch(r"-?\d{1,18}", value) else None
