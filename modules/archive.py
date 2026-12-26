"""ALF2 adds a four-byte CRC32 trailer to ALF1: big-endian dimensions, uint8, gray codec, three byte lengths.
Gray uses a frequency-table Huffman stream or fixed 16-bit LZW with a frozen
dictionary at 65536. ROI and edges are AGRLE streams, always in that order.
"""

from collections import Counter
from heapq import heapify, heappop, heappush
from struct import Struct, iter_unpack, pack
from zlib import crc32

import numpy as np

from .rle import rle_decode, rle_encode

HEADER = Struct(">4sIIBBIII")
MAGIC = b"ALF2"
CODECS = ("huffman", "lzw")


def tree(counts):
    heap = [(n, k, k) for k, n in counts.items()]
    heapify(heap)
    while len(heap) > 1:
        a, i, left = heappop(heap)
        b, j, right = heappop(heap)
        heappush(heap, (a + b, min(i, j), (left, right)))
    return heap[0][2]


def huffman_encode(data):
    counts = Counter(data)
    if not counts:
        raise ValueError("empty image")
    codes = {}

    def walk(node, code, width):
        if isinstance(node, int):
            codes[node] = code, max(1, width)
        else:
            walk(node[0], 2 * code, width + 1)
            walk(node[1], 2 * code + 1, width + 1)

    walk(tree(counts), 0, 0)
    out = bytearray(pack(">H", len(counts)))
    for k, n in sorted(counts.items()):
        out.extend(pack(">BI", k, n))
    acc = used = 0
    for k in data:
        code, n = codes[k]
        acc = (acc << n) | code
        used += n
        while used >= 8:
            used -= 8
            out.append(acc >> used)
            acc &= (1 << used) - 1
    if used:
        out.append(acc << (8 - used))
    return bytes(out)


def huffman_decode(data, size):
    n = int.from_bytes(data[:2], "big")
    start = 2 + 5 * n
    if not 1 <= n <= 256 or len(data) <= start:
        raise ValueError("bad Huffman header")
    counts = dict(iter_unpack(">BI", data[2:start]))
    if len(counts) != n or not min(counts.values()) or sum(counts.values()) != size:
        raise ValueError("bad frequencies")
    root = node = tree(counts)
    out = bytearray()
    for i in range(start, len(data)):
        for shift in range(7, -1, -1):
            bit = (data[i] >> shift) & 1
            if isinstance(node, tuple):
                node = node[bit]
            elif bit:
                raise ValueError("invalid singleton")
            if isinstance(node, int):
                out.append(node)
                node = root
                if len(out) == size:
                    if i != len(data) - 1 or data[i] & ((1 << shift) - 1) or Counter(out) != counts:
                        raise ValueError("invalid Huffman payload")
                    return bytes(out)
    raise ValueError("short Huffman stream")


def lzw_encode(data):
    if not data:
        raise ValueError("empty image")
    table = {}
    prefix = data[0]
    out = bytearray()
    for c in data[1:]:
        key = prefix, c
        if key in table:
            prefix = table[key]
        else:
            out.extend(pack(">H", prefix))
            if len(table) < 65536 - 256:
                table[key] = len(table) + 256
            prefix = c
    return bytes(out) + pack(">H", prefix)


def lzw_decode(data, size):
    if not data or len(data) % 2:
        raise ValueError("bad LZW length")
    table = [bytes([k]) for k in range(256)]
    out = bytearray()
    prev = b""
    for (code,) in iter_unpack(">H", data):
        if code < len(table):
            word = table[code]
        elif code == len(table) and prev:
            word = prev + prev[:1]
        else:
            raise ValueError("unknown LZW code")
        if len(out) + len(word) > size:
            raise ValueError("LZW overflow")
        out.extend(word)
        if prev and len(table) < 65536:
            table.append(prev + word[:1])
        prev = word
    if len(out) != size:
        raise ValueError("short LZW stream")
    return bytes(out)


def encode(
    gray: np.ndarray, roi: np.ndarray, edges: np.ndarray, *, codec: str | None = None
) -> tuple[bytes, dict]:
    """Choose the smaller gray stream and include two lossless RLE planes."""
    arrays = gray, roi, edges
    if (
        gray.ndim != 2
        or not gray.size
        or any(a.shape != gray.shape or a.dtype != np.uint8 for a in arrays)
    ):
        raise ValueError("expected three equal uint8 planes")
    raw = gray.tobytes()
    streams = huffman_encode(raw), lzw_encode(raw)
    masks = [rle_encode(a.tobytes()) for a in arrays[1:]]
    totals = [HEADER.size + 4 + len(x) + sum(map(len, masks)) for x in streams]
    choice = totals.index(min(totals)) if codec is None else CODECS.index(codec)
    parts = [streams[choice], *masks]
    header = HEADER.pack(MAGIC, *gray.shape, 1, choice, *map(len, parts))
    cr = 3 * gray.size / totals[choice]
    body = header + b"".join(parts)
    return body + pack(">I", crc32(body)), {
        "version": "ALF2",
        "checksum_bytes": 4,
        "codec": CODECS[choice],
        "raw_bytes": 3 * gray.size,
        "header_bytes": HEADER.size,
        "gray_stream_bytes": dict(zip(CODECS, map(len, streams))),
        "rle_bytes": list(map(len, masks)),
        "archive_bytes": dict(zip(CODECS, totals)),
        "selected_bytes": totals[choice],
        "Cr": cr,
        "Dr": 1 - 1 / cr,
    }


def decode(blob: bytes) -> tuple[np.ndarray, ...]:
    """Read ALF2 or a legacy ALF1 archive without accessing an input image."""
    if len(blob) < HEADER.size:
        raise ValueError("short header")
    magic, h, w, dtype, codec, x, y, z = HEADER.unpack_from(blob)
    if magic == MAGIC:
        if crc32(blob[:-4]) != int.from_bytes(blob[-4:], "big"):
            raise ValueError("archive checksum mismatch")
        blob = blob[:-4]
    if (
        magic not in (MAGIC, b"ALF1")
        or dtype != 1
        or codec > 1
        or not h * w
        or len(blob) != HEADER.size + x + y + z
    ):
        raise ValueError("invalid archive header")
    i = HEADER.size
    planes = [(huffman_decode, lzw_decode)[codec](blob[i : i + x], h * w)]
    for part in (blob[i + x : i + x + y], blob[i + x + y :]):
        if int.from_bytes(part[6:14], "big") != h * w:
            raise ValueError("mask length")
        planes.append(rle_decode(part))
    return tuple(np.frombuffer(p, np.uint8).reshape(h, w) for p in planes)


if __name__ == "__main__":
    from io import BytesIO
    import sys
    from pathlib import Path

    # Only the archive is read in this process. The caller compares the planes.
    for plane in decode(Path(sys.argv[1]).read_bytes()):
        # NumPy may use tofile on stdout, but a subprocess pipe cannot seek.
        buffer = BytesIO()
        np.save(buffer, plane, allow_pickle=False)
        sys.stdout.buffer.write(buffer.getbuffer())
