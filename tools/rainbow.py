"""PC-FX HuC6271 "Rainbow" strip codec (decoder), ported from Mednafen's rainbow.cpp.

A strip is 256x16 pixels, 16 MCUs of 4 Y 8x8 blocks + 1 U + 1 V (4:2:0).
Block marker: FF F8 <size16 BE> data   (FF FF additionally carries 2x64 quant bytes).
In the data stream every 0xFF byte is followed by a stuffing byte that is skipped.
"""
import numpy as np

def _tbl(base, codes, mn, mx):
    t = {}  # (nbits, code) -> value
    for n in range(2, 13):
        if mx[n] != 0xFFFF:
            for c in range(mn[n], mx[n] + 1):
                t[(n, c)] = codes[base[n] + c - mn[n]]
    return t

DC_Y = _tbl([0,0,0,0,7,0,8,9,0,0xB,0,0,0,0,0,0,0],
            [0,2,3,4,5,6,7,1,8,9,0xF,0x10,0x11,0x12,0x13,0x14,0x15,0x16,0x17,0x18,0x19,0x1A,0x1B,0x1C,0x1D,0x1E,0x1F],
            [0,0,0,0,0xE,0,0x3C,0x7A,0,0x1F0,0,0,0,0,0,0,0],
            [0xFFFF,0xFFFF,0xFFFF,6,0xE,0xFFFF,0x3C,0x7B,0xFFFF,0x1FF]+[0xFFFF]*7)
DC_UV = _tbl([0,0,0,3,4,5,6,7,8]+[0]*8, list(range(10)),
             [0,0,0,6,0xE,0x1E,0x3E,0x7E,0xFE]+[0]*8,
             [0xFFFF,0xFFFF,2,6,0xE,0x1E,0x3E,0x7E,0xFF]+[0xFFFF]*8)
_AC_TAIL = [0x09,0x19,0x29,0x39,0x49,0x59,0x69,0x79,0x89,0x99,0xA9,0xB9,0xC9,0xD9,0xE9,0xF9]
_AC_MID = [r * 16 + s for r in range(16) for s in range(1, 9)]
AC_Y = _tbl([0,0,0,2,3,5,9,0xD,0,0x10,0,0x12,0x22,0,0,0,0],
            [1,2,3,4,0x11,5,0x12,0x21,0,6,0x31,0x41,0x51,0x13,0x22,0x61,7,0x71] + _AC_TAIL +
            [c for c in _AC_MID if c not in (1,2,3,4,0x11,5,0x12,0x21,6,0x31,0x41,0x51,0x13,0x22,0x61,7,0x71)] + [0x10],
            [0,0,0,4,0xA,0x18,0x36,0x74,0,0x1DC,0,0x778,0xF10,0,0,0,0],
            [0xFFFF,0xFFFF,1,4,0xB,0x1A,0x39,0x76,0xFFFF,0x1DD,0xFFFF,0x787,0xF7F,0xFFFF,0xFFFF,0xFFFF,0xFFFF])
AC_UV = _tbl([0,0,0,2,3,5,0xA,0xB,0,0x10,0,0x12,0x22,0,0,0,0],
             [1,2,0x11,3,0x21,4,0x12,0x31,0x41,0,0x51,5,0x13,0x22,0x61,0x71,0x32,0x81] + _AC_TAIL +
             [c for c in _AC_MID if c not in (1,2,0x11,3,0x21,4,0x12,0x31,0x41,0x51,5,0x13,0x22,0x61,0x71,0x32,0x81)] + [0x10],
             [0,0,0,4,0xA,0x18,0x38,0x72,0,0x1DC,0,0x778,0xF10,0,0,0,0],
             [0xFFFF,0xFFFF,1,4,0xB,0x1B,0x38,0x76,0xFFFF,0x1DD,0xFFFF,0x787,0xF7F,0xFFFF,0xFFFF,0xFFFF,0xFFFF])

ZIGZAG = [0x01,0x08,0x10,0x09,0x02,0x03,0x0A,0x11,0x18,0x20,0x19,0x12,0x0B,0x04,0x05,0x0C,
          0x13,0x1A,0x21,0x28,0x30,0x29,0x22,0x1B,0x14,0x0D,0x06,0x07,0x0E,0x15,0x1C,0x23,
          0x2A,0x31,0x38,0x39,0x32,0x2B,0x24,0x1D,0x16,0x0F,0x17,0x1E,0x25,0x2C,0x33,0x3A,
          0x3B,0x34,0x2D,0x26,0x1F,0x27,0x2E,0x35,0x3C,0x3D,0x36,0x2F,0x37,0x3E,0x3F]

_k = np.arange(8)
_C = np.array([[np.sqrt((1 if u == 0 else 2) / 8) * np.cos((2 * x + 1) * u * np.pi / 16) for x in _k] for u in _k])

def idct(c):
    return 4 * (_C.T @ c.reshape(8, 8) @ _C)  # Mednafen jrevdct descales by +1 not +3: 4x orthonormal

def fdct(p):
    return (_C @ p @ _C.T) / 4


def unstuff(data):
    out = bytearray(); i = 0
    while i < len(data):
        out.append(data[i])
        i += 2 if data[i] == 0xFF else 1
    return bytes(out)


class Bits:
    def __init__(self, data):
        self.d = unstuff(data); self.p = 0
    def get(self, n):
        v = 0
        for _ in range(n):
            byte = self.p >> 3
            b = (self.d[byte] >> (7 - (self.p & 7))) & 1 if byte < len(self.d) else 0
            v = (v << 1) | b; self.p += 1
        return v
    def huff(self, t, maxbits):
        c = 0
        for n in range(1, maxbits + 1):
            c = (c << 1) | self.get(1)
            if (n, c) in t:
                return t[(n, c)]
        raise ValueError('bad huffman code at bit %d' % self.p)
    def signed(self, n):
        v = self.get(n)
        return v - (1 << n) + 1 if n and v < (1 << (n - 1)) else v


def _ac(b, t):
    """returns (zeroes, coeff); (0,0)=EOB, (1,0)=ZRL"""
    save = b.p
    if b.get(5) == 0x1F:
        return 0, 0
    b.p = save
    code = b.huff(t, 12)
    return code >> 4, b.signed(code & 0xF)


def _block(b, q, dc, t):
    dct = np.zeros(64); dct[0] = q[0] * dc
    count = 0
    while count < 63:
        z, c = _ac(b, t)
        if c == 0:
            if z == 0:
                break
            z = 15 if z == 1 else z
        count += z
        if count < 63:
            i = ZIGZAG[count]; count += 1
            dct[i] = q[i] * c
    return dct


def decode_strip(payload, qbase, qcur=None, nulls=None):
    """payload = bytes after the 4-byte header (and after the quant tables for FF FF).
    qbase = (qY[64], qUV[64]) from the last FF FF block; qcur = active tables, which persist
    across strips like the hardware registers (None = qbase).
    Returns (Y 16x256, U 8x128, V 8x128 float arrays centered on 0, qcur)."""
    qY, qUV = list((qcur or qbase)[0]), list((qcur or qbase)[1])
    b = Bits(payload)
    Y = np.zeros((16, 256)); U = np.zeros((8, 128)); V = np.zeros((8, 128))
    dcy = dcu = dcv = 0
    col = 0
    def dc_y():
        nonlocal qY, qUV
        while True:
            code = b.huff(DC_Y, 9)
            if code < 0xF:
                return 0, b.signed(code)
            if code == 0xF:
                z, _ = _ac(b, AC_Y)
                return z + 1, 0
            s = code - 0x10
            qY = [min(max((qbase[0][i] * s) >> 2, 1), 0xFE) for i in range(64)]
            qUV = [min(max(((qbase[1][i] * s) if i else qbase[1][i]) >> 2, 1), 0xFE) for i in range(64)]
    while col < 16:
        skip, d = dc_y()
        if skip:  # null run: columns filled with a register-defined colour (we use 0)
            if nulls is not None:
                nulls.extend(range(col, min(col + skip, 16)))
            col += skip; dcy = dcu = dcv = 0
            continue
        dcy += d
        blocks = []
        for k in range(4):
            if k:
                dcy += dc_y()[1]
            blocks.append(idct(_block(b, qY, dcy, AC_Y)))
        dcu += b.signed(b.huff(DC_UV, 8)); u = idct(_block(b, qUV, dcu, AC_UV))
        dcv += b.signed(b.huff(DC_UV, 8)); v = idct(_block(b, qUV, dcv, AC_UV))
        x = col * 16
        Y[0:8, x:x+8], Y[8:16, x:x+8], Y[0:8, x+8:x+16], Y[8:16, x+8:x+16] = blocks  # order TL, BL, TR, BR
        U[:, col*8:col*8+8] = u; V[:, col*8:col*8+8] = v
        col += 1
    return Y, U, V, (qY, qUV)


def parse_block(buf, pos):
    """buf[pos:pos+2] == FF Fx. In this game's streams a block always occupies size+10 bytes
    (marker + size + payload, then 8 zero bytes), stuffing included.
    returns (type, qtables or None, raw payload, end_pos)."""
    t = buf[pos + 1]; size = int.from_bytes(buf[pos+2:pos+4], 'big')
    i = pos + 4; q = None
    if t == 0xFF:
        q = (list(buf[i:i+64]), list(buf[i+64:i+128])); i += 128
    return t, q, buf[i:pos + 2 + size], pos + size + 10


def yuv_to_rgb(Y, U, V):
    U = U.repeat(2, 0).repeat(2, 1); V = V.repeat(2, 0).repeat(2, 1)
    y = Y + 128
    r = y + 1.402 * V; g = y - 0.344136 * U - 0.714136 * V; bl = y + 1.772 * U
    return np.clip(np.stack([r, g, bl], -1), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- encoder
def _inv(t):
    return {v: (n, c) for (n, c), v in t.items()}
_E_DC_Y, _E_DC_UV, _E_AC_Y, _E_AC_UV = _inv(DC_Y), _inv(DC_UV), _inv(AC_Y), _inv(AC_UV)


class BitWriter:
    def __init__(self):
        self.bits = []
    def put(self, n, v):
        self.bits += [(v >> (n - 1 - i)) & 1 for i in range(n)]
    def code(self, t, v):
        self.put(*t[v])
    def signed(self, v):
        """magnitude category + bits, JPEG style ('funny sign')"""
        n = abs(v).bit_length()
        self.put(n, v if v > 0 else v + (1 << n) - 1)
        return n
    def payload(self):
        b = self.bits + [0] * (-len(self.bits) % 8)
        raw = bytes(int(''.join(map(str, b[i:i+8])), 2) for i in range(0, len(b), 8))
        return raw.replace(b'\xff', b'\xff\x00')


def _enc_block(w, coeffs, q, dc_diff, dc_tab, ac_tab, luma, dz=0.5):
    n = abs(dc_diff).bit_length()
    if luma:
        w.code(_E_DC_Y, n)
    else:
        w.code(_E_DC_UV, n)
    w.signed(dc_diff)
    run = 0
    for k in range(63):
        i = ZIGZAG[k]
        r = coeffs[i] / q[i]
        v = 0 if abs(r) < dz else int(np.sign(r) * max(1, round(abs(r))))  # dz > 0.5 = dead zone
        v = max(-511, min(511, v))
        if v == 0:
            run += 1; continue
        while run > 15:
            w.code(ac_tab, 0x10); run -= 16
        size = abs(v).bit_length()
        if size == 9 and run * 16 + 9 not in ac_tab or (run * 16 + size) not in ac_tab:
            v = max(-255, min(255, v)); size = abs(v).bit_length()
        w.code(ac_tab, run * 16 + size); w.signed(v); run = 0
    if run:
        w.put(5, 0x1F)  # EOB


def encode_strip(Y, U, V, qbase, scale, nulls=(), dz=0.5):
    """Y 16x256, U/V 8x128 (centered on 0). Emits a quant-scale code first, so the active tables
    become qbase*scale>>2 (and persist into later strips, as the hardware does).
    Returns (payload bytes (stuffed), qcur)."""
    qY = [min(max((qbase[0][i] * scale) >> 2, 1), 0xFE) for i in range(64)]
    qUV = [min(max(((qbase[1][i] * scale) if i else qbase[1][i]) >> 2, 1), 0xFE) for i in range(64)]
    w = BitWriter()
    w.code(_E_DC_Y, 0x10 + scale)
    py = pu = pv = 0
    col = 0
    while col < 16:
        if col in nulls:  # reproduce the null run (DC code 0xF + run length via an AC code)
            k = 1
            while col + k < 16 and col + k in nulls and k < 16:
                k += 1
            w.code(_E_DC_Y, 0xF)
            if k == 1:
                w.put(5, 0x1F)
            elif k == 2:
                w.code(_E_AC_Y, 0x10)
            else:
                w.code(_E_AC_Y, ((k - 1) << 4) | 1); w.put(1, 1)
            py = pu = pv = 0; col += k
            continue
        x = col * 16
        blocks = [Y[0:8, x:x+8], Y[8:16, x:x+8], Y[0:8, x+8:x+16], Y[8:16, x+8:x+16]]
        for blk in blocks:
            c = fdct(blk).reshape(64)
            dc = max(-511, min(511, int(round(c[0] / qY[0]))))
            if abs(dc - py) > 511: dc = py + (511 if dc > py else -511)
            _enc_block(w, c, qY, dc - py, None, _E_AC_Y, True, dz); py = dc
        for plane, prev in ((U, 'u'), (V, 'v')):
            c = fdct(plane[:, col*8:col*8+8]).reshape(64)
            dc = max(-511, min(511, int(round(c[0] / qUV[0]))))
            p0 = pu if prev == 'u' else pv
            _enc_block(w, c, qUV, dc - p0, None, _E_AC_UV, False, dz)
            if prev == 'u': pu = dc
            else: pv = dc
        col += 1
    return w.payload(), (qY, qUV)


def rgb_to_yuv(rgb):
    r, g, b = [rgb[..., i].astype(float) for i in range(3)]
    Y = 0.299 * r + 0.587 * g + 0.114 * b - 128
    U = (b - (Y + 128)) / 1.772; V = (r - (Y + 128)) / 1.402
    sub = lambda P: P.reshape(P.shape[0] // 2, 2, P.shape[1] // 2, 2).mean((1, 3))
    return Y, sub(U), sub(V)
