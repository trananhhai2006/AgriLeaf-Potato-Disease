"""Count/value RLE with original byte length."""
_RLE_MAGIC = b"AGRLE\x01"


def rle_encode(data: bytes | bytearray | memoryview) -> bytes:
    """Encode a byte string as count/value pairs for a transparent RLE example."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("RLE input must be bytes-like")
    source = bytes(data)
    encoded = bytearray(_RLE_MAGIC)
    encoded.extend(len(source).to_bytes(8, "big"))
    if not source:
        return bytes(encoded)
    run_value = source[0]
    run_length = 1
    for value in source[1:]:
        if value == run_value and run_length < 255:
            run_length += 1
        else:
            encoded.extend((run_length, run_value))
            run_value = value
            run_length = 1
    encoded.extend((run_length, run_value))
    return bytes(encoded)


def rle_decode(encoded: bytes | bytearray | memoryview) -> bytes:
    """Decode and validate the count/value representation from :func:`rle_encode`."""
    if not isinstance(encoded, (bytes, bytearray, memoryview)):
        raise TypeError("RLE data must be bytes-like")
    source = bytes(encoded)
    header_size = len(_RLE_MAGIC) + 8
    if len(source) < header_size or not source.startswith(_RLE_MAGIC):
        raise ValueError("Invalid RLE header")
    expected_size = int.from_bytes(source[len(_RLE_MAGIC) : header_size], "big")
    payload = source[header_size:]
    if len(payload) % 2:
        raise ValueError("Invalid RLE count/value payload")
    decoded = bytearray()
    for offset in range(0, len(payload), 2):
        count, value = payload[offset : offset + 2]
        if count == 0 or len(decoded) + count > expected_size:
            raise ValueError("Invalid RLE run length")
        decoded.extend([value] * count)
    if len(decoded) != expected_size:
        raise ValueError("RLE decoded length does not match header")
    return bytes(decoded)
