"""rebuild_bin.py original.bin patched.iso out.bin [skip_sectors]
Writes the 2048-byte user data of patched.iso into the MODE1/2352 sectors of original.bin,
recomputing EDC and ECC for every sector whose data changed. skip_sectors = pregap sectors
that are in the .bin but not in the .iso (0 for tracks 3-13)."""
import sys

# EDC: CRC-32 reflected, polynomial 0xD8018001 (CD-ROM)
EDC = []
for i in range(256):
    e = i
    for _ in range(8):
        e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC.append(e)
F = [0] * 256; B = [0] * 256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0)
    F[i] = j & 0xFF; B[i ^ j & 0xFF] = i


def edc(data):
    e = 0
    for b in data:
        e = (e >> 8) ^ EDC[(e ^ b) & 0xFF]
    return e


def ecc_block(s, major, minor, mmult, minc, out_off):
    size = major * minor
    for m in range(major):
        idx = (m >> 1) * mmult + (m & 1)
        a = b = 0
        for _ in range(minor):
            t = s[12 + idx]
            idx += minc
            if idx >= size:
                idx -= size
            a ^= t; b ^= t; a = F[a]
        a = B[F[a] ^ b]
        s[out_off + m] = a
        s[out_off + m + major] = a ^ b


def fix_sector(s):
    s[0x810:0x814] = edc(s[0:0x810]).to_bytes(4, 'little')
    s[0x814:0x81C] = b'\0' * 8
    ecc_block(s, 86, 24, 2, 86, 0x81C)    # P
    ecc_block(s, 52, 43, 86, 88, 0x8C8)   # Q


def main():
    orig, iso, dst = sys.argv[1:4]
    skip = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    raw = bytearray(open(orig, 'rb').read()); data = open(iso, 'rb').read()
    changed = 0
    for n in range(len(data) // 2048):
        o = (n + skip) * 2352
        new = data[n*2048:(n+1)*2048]
        if raw[o+16:o+2064] != new:
            s = bytearray(raw[o:o+2352]); s[16:2064] = new
            fix_sector(s); raw[o:o+2352] = s; changed += 1
    open(dst, 'wb').write(raw)
    print(dst, 'sectors rewritten:', changed)


if __name__ == '__main__':
    main()
