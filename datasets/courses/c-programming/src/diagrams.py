"""Pure standard-library PNG diagram drawing (no third-party packages, no fonts).

A tiny 5x7 bitmap font and a few drawing helpers produce the course diagrams as PNG files, which is
the only image format a course package accepts besides JPEG, GIF and WebP (SVG is not allowed).
Deterministic: the same call always writes the same bytes.
"""

import struct
import zlib
from pathlib import Path

FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    ".": "00000 00000 00000 00000 00000 00000 00100",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    ">": "10000 01000 00100 00010 00100 01000 10000",
    "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
    "+": "00000 00100 00100 11111 00100 00100 00000",
    "/": "00001 00001 00010 00100 01000 10000 10000",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    ",": "00000 00000 00000 00000 00100 00100 01000",
    "=": "00000 00000 11111 00000 11111 00000 00000",
    "_": "00000 00000 00000 00000 00000 00000 11111",
    "*": "00000 10101 01110 11111 01110 10101 00000",
    "&": "01100 10010 10100 01000 10101 10010 01101",
    "[": "01110 01000 01000 01000 01000 01000 01110",
    "]": "01110 00010 00010 00010 00010 00010 01110",
    "\\": "10000 10000 01000 00100 00010 00001 00001",
    "<": "00010 00100 01000 10000 01000 00100 00010",
    "%": "11001 11010 00010 00100 01000 01011 10011",
    ";": "00000 00100 00100 00000 00100 00100 01000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}

WHITE = (255, 255, 255)
INK = (31, 41, 55)
BLUE = (37, 99, 235)
LIGHT_BLUE = (219, 234, 254)
GREEN = (22, 163, 74)
LIGHT_GREEN = (220, 252, 231)
AMBER = (217, 119, 6)
LIGHT_AMBER = (254, 243, 199)
GREY = (243, 244, 246)
SCALE = 3


class Canvas:
    def __init__(self, width: int, height: int) -> None:
        self.w, self.h = width, height
        self.px = [[WHITE] * width for _ in range(height)]

    def rect(self, x: int, y: int, w: int, h: int, fill: tuple[int, int, int], border: tuple[int, int, int] = INK) -> None:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                edge = yy < y + 2 or yy >= y + h - 2 or xx < x + 2 or xx >= x + w - 2
                self.px[yy][xx] = border if edge else fill

    def _dot(self, x: int, y: int, color: tuple[int, int, int]) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = color

    @staticmethod
    def text_width(text: str) -> int:
        return len(text) * 6 * SCALE - SCALE

    def text(self, x: int, y: int, text: str, color: tuple[int, int, int] = INK) -> None:
        for ch in text.upper():
            rows = FONT.get(ch, FONT[" "]).split()
            for ry, bits in enumerate(rows):
                for rx, bit in enumerate(bits):
                    if bit == "1":
                        for dy in range(SCALE):
                            for dx in range(SCALE):
                                self._dot(x + rx * SCALE + dx, y + ry * SCALE + dy, color)
            x += 6 * SCALE

    def label(self, x: int, y: int, w: int, h: int, lines: list[str], fill: tuple[int, int, int], color: tuple[int, int, int] = INK) -> None:
        """A filled box with centred text lines."""
        self.rect(x, y, w, h, fill)
        line_h = 7 * SCALE + 6
        top = y + (h - (len(lines) * line_h - 6)) // 2
        for i, line in enumerate(lines):
            self.text(x + (w - self.text_width(line)) // 2, top + i * line_h, line, color)

    def line(self, x1: int, y1: int, x2: int, y2: int, color: tuple[int, int, int] = INK) -> None:
        # axis-aligned lines only (2 px thick)
        if x1 == x2:
            for yy in range(min(y1, y2), max(y1, y2) + 1):
                self._dot(x1, yy, color)
                self._dot(x1 + 1, yy, color)
        else:
            for xx in range(min(x1, x2), max(x1, x2) + 1):
                self._dot(xx, y1, color)
                self._dot(xx, y1 + 1, color)

    def arrow_right(self, x1: int, x2: int, y: int) -> None:
        self.line(x1, y, x2 - 10, y)
        for i in range(10):
            for j in range(-i // 2, i // 2 + 1):
                self._dot(x2 - 10 + i, y + j, INK)

    def arrow_down(self, x: int, y1: int, y2: int) -> None:
        self.line(x, y1, x, y2 - 10)
        for i in range(10):
            for j in range(-i // 2, i // 2 + 1):
                self._dot(x + j, y2 - 10 + i, INK)

    def save(self, path: Path) -> None:
        raw = b"".join(b"\x00" + bytes(c for p in row for c in p) for row in self.px)

        def chunk(tag: bytes, data: bytes) -> bytes:
            body = tag + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(raw, 9))
        png += chunk(b"IEND", b"")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(png)



def compile_pipeline(path: Path) -> None:
    c = Canvas(1000, 200)
    xs = [20, 215, 410, 605, 800]
    labels = [["HELLO.C", "SOURCE"], ["GCC", "COMPILES"], ["HELLO.O", "OBJECT"], ["LINKER", "ADDS LIBC"], ["HELLO", "PROGRAM"]]
    fills = [LIGHT_BLUE, GREY, LIGHT_AMBER, LIGHT_GREEN, WHITE]
    for x, lab, fill in zip(xs, labels, fills):
        c.label(x, 60, 180, 80, lab, fill)
    for a, b in zip(xs, xs[1:]):
        c.arrow_right(a + 182, b - 2, 100)
    c.text(20, 14, "FROM SOURCE TO RUNNING PROGRAM", INK)
    c.save(path)


def memory_layout(path: Path) -> None:
    c = Canvas(760, 500)
    c.text(130, 8, "HIGH ADDRESS", INK)
    c.label(130, 40, 500, 80, ["STACK", "LOCALS AND CALLS"], LIGHT_BLUE)
    c.label(130, 130, 500, 44, ["FREE SPACE"], WHITE)
    c.label(130, 184, 500, 80, ["HEAP", "MALLOC MEMORY"], LIGHT_GREEN)
    c.label(130, 274, 500, 80, ["GLOBALS", "GLOBAL AND STATIC DATA"], LIGHT_AMBER)
    c.label(130, 364, 500, 80, ["CODE", "MACHINE INSTRUCTIONS"], GREY)
    c.text(130, 458, "LOW ADDRESS", INK)
    c.save(path)


def pointer_memory(path: Path) -> None:
    c = Canvas(800, 300)
    c.text(40, 20, "INT AGE = 25;   INT *P = &AGE;", INK)
    c.label(40, 80, 300, 120, ["P", "HOLDS 1000"], LIGHT_BLUE)
    c.label(460, 80, 300, 120, ["AGE = 25", "AT ADDRESS 1000"], LIGHT_GREEN)
    c.arrow_right(342, 458, 140)
    c.text(40, 240, "*P MEANS THE VALUE AT THAT ADDRESS", INK)
    c.save(path)


def array_memory(path: Path) -> None:
    c = Canvas(800, 270)
    c.text(20, 16, "ARRAY A OF 5 INT, CONSECUTIVE MEMORY", INK)
    for i, value in enumerate((10, 20, 30, 40, 50)):
        x = 20 + i * 150
        c.label(x, 70, 140, 80, [str(value)], LIGHT_BLUE)
        idx = f"A[{i}]"
        c.text(x + (140 - Canvas.text_width(idx)) // 2, 170, idx, INK)
    c.text(20, 225, "INDEX STARTS AT 0, LAST IS 4", INK)
    c.save(path)


def string_memory(path: Path) -> None:
    c = Canvas(800, 270)
    c.text(20, 16, "THE STRING HELLO IN MEMORY", INK)
    for i, ch in enumerate(("H", "E", "L", "L", "O", "\0")):
        x = 20 + i * 125
        c.label(x, 70, 115, 80, [ch], LIGHT_AMBER if i == 5 else LIGHT_BLUE)
        idx = f"[{i}]"
        c.text(x + (115 - Canvas.text_width(idx)) // 2, 170, idx, INK)
    c.text(20, 225, "STRLEN = 5   SIZEOF = 6", INK)
    c.save(path)


def struct_layout(path: Path) -> None:
    c = Canvas(700, 330)
    c.text(20, 12, "STRUCT STUDENT", INK)
    c.rect(20, 50, 660, 260, WHITE)
    c.label(40, 66, 620, 70, ["NAME", "CHAR NAME[20]"], LIGHT_BLUE)
    c.label(40, 146, 620, 70, ["ROLL", "INT ROLL"], LIGHT_GREEN)
    c.label(40, 226, 620, 70, ["GPA", "DOUBLE GPA"], LIGHT_AMBER)
    c.save(path)


def malloc_free(path: Path) -> None:
    c = Canvas(980, 220)
    xs = [20, 270, 520, 770]
    spec = [(["MALLOC", "GET MEMORY"], LIGHT_BLUE), (["USE IT", "CHECK NULL"], LIGHT_GREEN), (["FREE", "GIVE BACK"], LIGHT_AMBER), (["SET NULL", "P = NULL"], GREY)]
    for x, (lab, fill) in zip(xs, spec):
        c.label(x, 70, 190, 90, lab, fill)
    for a, b in zip(xs, xs[1:]):
        c.arrow_right(a + 192, b - 2, 115)
    c.text(20, 20, "LIFE OF A HEAP BLOCK", INK)
    c.save(path)


def file_io(path: Path) -> None:
    c = Canvas(980, 220)
    xs = [20, 270, 520, 770]
    spec = [(["FOPEN", "OPEN FILE"], LIGHT_BLUE), (["CHECK", "NOT NULL"], LIGHT_AMBER), (["READ OR", "WRITE"], LIGHT_GREEN), (["FCLOSE", "ALWAYS"], GREY)]
    for x, (lab, fill) in zip(xs, spec):
        c.label(x, 70, 190, 90, lab, fill)
    for a, b in zip(xs, xs[1:]):
        c.arrow_right(a + 192, b - 2, 115)
    c.text(20, 20, "STEPS OF FILE HANDLING", INK)
    c.save(path)


ALL = {
    "compile-pipeline.png": compile_pipeline,
    "memory-layout.png": memory_layout,
    "pointer-memory.png": pointer_memory,
    "array-memory.png": array_memory,
    "string-memory.png": string_memory,
    "struct-layout.png": struct_layout,
    "malloc-free.png": malloc_free,
    "file-io.png": file_io,
}


def build_all(target: Path) -> list[str]:
    for name, draw in ALL.items():
        draw(target / name)
    return sorted(ALL)
