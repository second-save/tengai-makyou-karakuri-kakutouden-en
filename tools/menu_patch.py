"""menu_patch.py t02.iso out.iso : translate the options menu strings in place.

The menu is printed with "%s" into a text window, one "\\n\\0"-terminated line per pointer (pointer table in the
overlay), in a font where full-width glyphs are 12 px and half-width ASCII is 8 px (measured in Mednafen).
English lines therefore can't keep the Japanese byte counts: wider lines wrap and scroll the window, which
misaligns every row. Each line is rebuilt so its options start at the same pixel column as the Japanese
(the cursor arrows are drawn at fixed x), padded with full-width (12 px) and half-width (8 px) spaces,
then terminated early; the leftover bytes are zeroed. Both copies of the menu text are patched."""
import sys

COPIES = (0x3E114, 0x462E2)        # first line of each copy (track-2 offsets after the 225-sector pregap)
BUTTONS = (0x40360, 0x486C8)       # 'Ⅰボタン'..'Ⅵボタン' table of each copy
F = '　'                       # full-width space, 12 px

# (Japanese, English): option columns must line up (checked in main against OPTIONS)
STRINGS = [
    ('　敵の腕前　　　ほどよい　　　つわもの', F + 'CPU Level' + F + 'Normal' + F * 3 + 'Hard'),
    ('　勝利本数　　　一本　　 二本　　 三本', F + 'Rounds' + F * 3 + '1' + F * 4 + '2' + F * 4 + '3'),
    ('ボタン設定　　　ＰＡＤ１　　　ＰＡＤ２', 'Buttons' + F * 2 + '  Pad 1' + F * 3 + ' Pad 2'),
    ('　攻　撃　', F + 'Attack'),
    ('　　技　　', F + 'Special'),
    ('　防　御　', F + 'Guard'),
    ('　回　避　', F + 'Dodge'),
    ('　挑　発　', F + 'Taunt'),
    ('　　術　　', F + 'Magic'),
    ('基本設定', 'Defaults'),
]
OPTIONS = [['Normal', 'Hard'], ['1', '2', '3'], ['Pad 1', 'Pad 2']]   # option words of the first 3 lines
BUTTON_NAMES = ['Btn I', 'Btn II', 'Btn III', 'Btn IV', 'Btn V', 'Btn VI']


def px(s):
    return sum(8 if c.isascii() else 12 for c in s)


def px_starts(s):
    """pixel x of every word after the first (Japanese words have no inner spaces)"""
    out = []
    for i, c in enumerate(s):
        if i and c not in ' 　' and s[i-1] in ' 　' and s[:i].strip(' 　'):
            out.append(px(s[:i]))
    return out


def put(d, p, orig_len, text):
    """write text + '\\n\\0' over a line of orig_len bytes (+ its '\\n\\0'), zero the rest"""
    b = text.encode('shift_jis')
    assert len(b) <= orig_len, (text, len(b), orig_len)
    assert d[p + orig_len:p + orig_len + 2] == b'\n\0', hex(p)
    d[p:p + orig_len + 2] = b + b'\n\0' + bytes(orig_len - len(b))


def main():
    for (jp, en), opts in zip(STRINGS, OPTIONS):
        got = [px(en[:en.index(o)]) for o in opts]
        assert got == px_starts(jp) and px(en) <= px(jp), (en, got, px_starts(jp), px(en), px(jp))
    d = bytearray(open(sys.argv[1], 'rb').read())
    for base in COPIES:
        p = base
        for jp, en in STRINGS:
            orig = jp.encode('shift_jis')
            while d[p:p+2] == b'\n\0':  # copy 1 has an empty line after the button line
                p += 2
            if d[p:p+len(orig)] != orig:  # copy 1 has no rounds line
                assert '勝利本数' in jp, ('unexpected bytes at %x' % p, jp)
                continue
            put(d, p, len(orig), en)
            p += len(orig) + 2
    for base in BUTTONS:
        for k, name in enumerate(BUTTON_NAMES):
            p = base + 10 * k
            assert d[p:p+2] == bytes([0x87, 0x54 + k]) and d[p+2:p+8] == 'ボタン'.encode('shift_jis'), hex(p)
            put(d, p, 8, name)
    open(sys.argv[2], 'wb').write(d)
    print('options menu strings patched')


if __name__ == '__main__':
    main()
