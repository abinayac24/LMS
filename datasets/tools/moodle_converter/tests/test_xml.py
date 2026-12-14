"""Hardened XML parsing (standard library only; defusedxml is not approved)."""

import unittest

from moodle_converter.errors import ConversionRefused
from moodle_converter.limits import Limits
from moodle_converter.xmlsafe import parse_xml, text


class XmlTests(unittest.TestCase):
    def refused(self, data: bytes, limits: Limits | None = None) -> str:
        with self.assertRaises(ConversionRefused) as caught:
            parse_xml(data, "test.xml", limits or Limits())
        return caught.exception.code

    def test_valid_document(self) -> None:
        root = parse_xml(b'<?xml version="1.0" encoding="UTF-8"?>\n<a><b>1</b><c>$@NULL@$</c></a>', "t", Limits())
        self.assertEqual(text(root, "b"), "1")
        self.assertIsNone(text(root, "c"))
        self.assertIsNone(text(root, "missing"))

    def test_internal_entity_expansion_refused(self) -> None:
        laughs = (b'<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol">'
                  b'<!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">]><lolz>&lol2;</lolz>')
        self.assertEqual(self.refused(laughs), "XML_DTD_FORBIDDEN")

    def test_external_entity_refused(self) -> None:
        xxe = b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><a>&xxe;</a>'
        self.assertEqual(self.refused(xxe), "XML_DTD_FORBIDDEN")
        self.assertEqual(self.refused(b'<!doctype a SYSTEM "http://example.invalid/a.dtd"><a/>'), "XML_DTD_FORBIDDEN")

    def test_malformed_refused(self) -> None:
        self.assertEqual(self.refused(b"<a><b></a>"), "XML_MALFORMED")
        self.assertEqual(self.refused(b""), "XML_MALFORMED")
        self.assertEqual(self.refused(b"<a>&undefined;</a>"), "XML_MALFORMED")

    def test_encoding_rules(self) -> None:
        self.assertEqual(self.refused("<a/>".encode("utf-16")), "XML_ENCODING_INVALID")
        self.assertEqual(self.refused(b'<?xml version="1.0" encoding="ISO-8859-1"?><a/>'), "XML_ENCODING_INVALID")
        self.assertEqual(self.refused(b"<a>\xff</a>"), "XML_ENCODING_INVALID")
        self.assertEqual(self.refused(b"<a>\x00</a>"), "XML_ENCODING_INVALID")

    def test_depth_and_size_limits(self) -> None:
        deep = b"<a>" * 20 + b"</a>" * 20
        self.assertEqual(self.refused(deep, Limits(max_xml_depth=10)), "XML_TOO_DEEP")
        wide = b"<a>" + b"<b/>" * 50 + b"</a>"
        self.assertEqual(self.refused(wide, Limits(max_xml_elements=10)), "XML_TOO_MANY_ELEMENTS")
        self.assertEqual(self.refused(b"<a/>" + b" " * 100, Limits(max_xml_bytes=10)), "XML_TOO_LARGE")


if __name__ == "__main__":
    unittest.main()
