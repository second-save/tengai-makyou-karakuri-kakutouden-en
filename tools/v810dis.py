"""v810dis.py file offset length base [start] : minimal NEC V810 disassembler (enough to read game code).
Prints address, raw halfwords and the instruction; immediates in hex."""
import sys, struct

R = ['r%d' % i for i in range(32)]; R[3] = 'sp'; R[31] = 'lp'
F1 = {0x00: 'mov', 0x01: 'add', 0x02: 'sub', 0x03: 'cmp', 0x04: 'shl', 0x05: 'shr', 0x06: 'jmp', 0x07: 'sar',
      0x08: 'mul', 0x09: 'div', 0x0A: 'mulu', 0x0B: 'divu', 0x0C: 'or', 0x0D: 'and', 0x0E: 'xor', 0x0F: 'not'}
F2 = {0x10: 'mov', 0x11: 'add', 0x12: 'setf', 0x13: 'cmp', 0x14: 'shl', 0x15: 'shr', 0x16: 'cli', 0x17: 'sar',
      0x18: 'trap', 0x19: 'reti', 0x1A: 'halt', 0x1C: 'ldsr', 0x1D: 'stsr', 0x1E: 'sei', 0x1F: 'bstr'}
F5 = {0x28: 'movea', 0x29: 'addi', 0x2C: 'ori', 0x2D: 'andi', 0x2E: 'xori', 0x2F: 'movhi'}
F6 = {0x30: 'ld.b', 0x31: 'ld.h', 0x33: 'ld.w', 0x34: 'st.b', 0x35: 'st.h', 0x37: 'st.w',
      0x38: 'in.b', 0x39: 'in.h', 0x3A: 'caxi', 0x3B: 'in.w', 0x3C: 'out.b', 0x3D: 'out.h', 0x3F: 'out.w'}
BC = ['bv', 'bc', 'bz', 'bnh', 'bn', 'br', 'blt', 'ble', 'bnv', 'bnc', 'bnz', 'bh', 'bp', 'nop', 'bge', 'bgt']
BSTR = {0: 'sch0bsu', 1: 'sch0bsd', 2: 'sch1bsu', 3: 'sch1bsd', 8: 'orbsu', 9: 'andbsu', 10: 'xorbsu', 11: 'movbsu',
        12: 'ornbsu', 13: 'andnbsu', 14: 'xornbsu', 15: 'notbsu'}


def sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def dis(code, base):
    """yields (addr, size, text)"""
    p = 0
    while p + 2 <= len(code):
        h = struct.unpack_from('<H', code, p)[0]; a = base + p
        op = h >> 10; r2 = (h >> 5) & 31; r1 = h & 31
        if h >> 13 == 0b100:
            disp = sx(h & 0x1FF, 9); yield a, 2, '%s 0x%x' % (BC[(h >> 9) & 15], a + disp); p += 2; continue
        if op in F1:
            yield a, 2, ('jmp [%s]' % R[r1]) if op == 0x06 else '%s %s, %s' % (F1[op], R[r1], R[r2]); p += 2; continue
        if op in F2:
            n = F2[op]
            if op == 0x1F:
                t = BSTR.get(r1, 'bstr?%d' % r1)
            elif op in (0x16, 0x19, 0x1A, 0x1E):
                t = n
            elif op in (0x10, 0x11, 0x13):
                t = '%s %d, %s' % (n, sx(r1, 5), R[r2])
            else:
                t = '%s %d, %s' % (n, r1, R[r2])
            yield a, 2, t; p += 2; continue
        if p + 4 > len(code):
            break
        h2 = struct.unpack_from('<H', code, p + 2)[0]
        if op in (0x2A, 0x2B):
            disp = sx(((h & 0x3FF) << 16) | h2, 26)
            yield a, 4, '%s 0x%x' % ('jr' if op == 0x2A else 'jal', a + disp)
        elif op in F5:
            yield a, 4, '%s 0x%x, %s, %s' % (F5[op], h2, R[r1], R[r2])
        elif op in F6:
            disp = sx(h2, 16)
            if op >= 0x34 and op != 0x38 and op != 0x39 and op != 0x3B:
                yield a, 4, '%s %s, %d[%s]' % (F6[op], R[r2], disp, R[r1])
            else:
                yield a, 4, '%s %d[%s], %s' % (F6[op], disp, R[r1], R[r2])
        else:
            yield a, 4, '.word %04x %04x (op %02x)' % (h, h2, op)
        p += 4


if __name__ == '__main__':
    path, off, ln, base = sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3], 0), int(sys.argv[4], 0)
    code = open(path, 'rb').read()[off:off + ln]
    for a, n, t in dis(code, base):
        print('%06x  %s' % (a, t))
