"""Independent ALF2 reader. No imports from the production codec."""

import struct
import sys
import zlib
from pathlib import Path

import numpy as np


def decode(data):
    magic, h, w, typ, codec, l, r, e = struct.unpack(">4sIIBBIII", data[:26])
    assert magic == b"ALF2" and typ == 1 and codec in (0, 1) and len(data) == 30 + l + r + e
    assert zlib.crc32(data[:-4]) == int.from_bytes(data[-4:], "big")
    s = data[26 : 26 + l]
    out = bytearray()
    if codec:
        table = {i: bytes([i]) for i in range(256)}
        prev = b""
        for (code,) in struct.iter_unpack(">H", s):
            if code not in table:
                assert code == len(table) and prev
            now = table.get(code, prev + prev[:1])
            out.extend(now)
            if prev and len(table) < 65536:
                table[len(table)] = prev + now[:1]
            prev = now
    else:
        n = int.from_bytes(s[:2], "big")
        nodes = [(num, k, k) for k, num in struct.iter_unpack(">BI", s[2 : 2 + 5 * n])]
        while len(nodes) > 1:
            nodes.sort()
            (u, i, a), (v, j, b) = nodes[:2]
            nodes[:2] = [(u + v, min(i, j), (a, b))]
        codebook = {}

        def walk(node, bits):
            if isinstance(node, int):
                codebook[bits or "0"] = node
            else:
                walk(node[0], bits + "0")
                walk(node[1], bits + "1")

        walk(nodes[0][2], "")
        prefix = ""
        bits = np.unpackbits(np.frombuffer(s[2 + 5 * n :], np.uint8))
        for i, bit in enumerate(bits):
            prefix += "1" if bit else "0"
            if prefix in codebook:
                out.append(codebook[prefix])
                prefix = ""
                if len(out) == w * h:
                    assert len(bits) - i <= 8 and not bits[i + 1 :].any()
                    break
    yield np.frombuffer(out, np.uint8).reshape(h, w)
    for part in [data[26 + l : 26 + l + r], data[26 + l + r : -4]]:
        assert part[:6] == b"AGRLE\x01" and int.from_bytes(part[6:14], "big") == w * h
        pairs = np.frombuffer(part[14:], np.uint8).reshape(-1, 2)
        assert pairs[:, 0].all()
        yield np.repeat(pairs[:, 1], pairs[:, 0]).reshape(h, w)


if __name__ == "__main__":
    from io import BytesIO
    for name in sys.argv[1:]:
        for x in decode(Path(name).read_bytes()):
            # NumPy may use tofile on stdout, but a subprocess pipe cannot seek.
            buffer = BytesIO()
            np.save(buffer, x, allow_pickle=False)
            sys.stdout.buffer.write(buffer.getbuffer())
