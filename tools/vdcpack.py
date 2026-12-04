"""VDC graphics packer used by the title overlay (V810 routine 0x4294c, called from 0x43060).

Stream: mode byte (0/3 = 128-byte sprite cells, 1/2 = 32-byte BG tiles), u16 LE cell count, then per
16-bit word two flag bits (MSB first, a new flag byte is read whenever 8 bits are used): bit set = low
byte / high byte present (else 0). The word is XORed with the previous word; the previous word is
reset to 0 at the start of every plane (16 words for sprites, 8 for tiles). Words go straight to the
VDC data port, so the decoded data never exists in RAM.

python3 vdcpack.py decode in.bin offset out.bin   (prints the packed length)
"""
import sys


def plane_words(mode):
    return 16 if mode in (0, 3) else 8


def decode(d, p):
    """returns (mode, decoded bytes as VRAM little-endian words, packed length)"""
    start = p
    mode = d[p]; count = d[p+1] | d[p+2] << 8; p += 3
    per = plane_words(mode); planes = count * (4 if mode in (0, 3) else 2)
    out = bytearray(); flag = 0; mask = 0
    for _ in range(planes):
        prev = 0
        for _ in range(per):
            cur = 0
            for shift in (0, 8):
                if not mask:
                    flag = d[p]; p += 1; mask = 0x80
                if flag & mask:
                    cur |= d[p] << shift; p += 1
                mask >>= 1
            cur ^= prev; prev = cur
            out += cur.to_bytes(2, 'little')
    return mode, bytes(out), p - start


def encode(mode, data, size=None):
    """inverse of decode: data = VRAM bytes (little-endian words), whole cells.
    size: pad to exactly this many bytes by storing some zero bytes explicitly (flag set, byte 00), for streams
    the game reads back-to-back, where the next stream starts where this one ends."""
    per = plane_words(mode); cell = 128 if mode in (0, 3) else 32
    assert len(data) % cell == 0
    words = [data[i] | data[i+1] << 8 for i in range(0, len(data), 2)]
    out = bytearray([mode, (len(data) // cell) & 0xFF, (len(data) // cell) >> 8])
    bits = []; body = []
    for i in range(0, len(words), per):
        prev = 0
        for w in words[i:i+per]:
            x = w ^ prev; prev = w
            for b in (x & 0xFF, x >> 8):
                bits.append(b != 0); body.append(b if b else None)
    if size is not None:
        extra = size - (3 + (len(bits) + 7) // 8 + sum(bits))
        assert extra >= 0, ('does not fit', extra)
        for i in range(len(bits)):
            if not extra: break
            if not bits[i]: bits[i] = True; body[i] = 0; extra -= 1
        assert not extra
    # interleave: a flag byte is emitted right before the first item it governs
    for k in range(0, len(bits), 8):
        grp = bits[k:k+8]
        out.append(sum(1 << (7 - j) for j, b in enumerate(grp) if b))
        out += bytes(b for b in body[k:k+8] if b is not None)
    return bytes(out)


if __name__ == '__main__':
    if sys.argv[1] == 'decode':
        d = open(sys.argv[2], 'rb').read()
        mode, data, n = decode(d, int(sys.argv[3], 0))
        open(sys.argv[4], 'wb').write(data)
        print('mode', mode, 'decoded', len(data), 'bytes, packed length', n)
