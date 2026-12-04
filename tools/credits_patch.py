"""credits_patch.py t02.iso out.iso : English ending credits.

The ending overlay (track-2 0x1F2000, a u32 size then code, loaded at RAM 0x40000) scrolls one credit line per entry
of a u32 pointer table (track-2 0x1F6E9C..0x1F71B0). The pointers go into a pool of NUL-terminated Shift-JIS strings
(0x1F4BD0..0x1F5333); blank lines all point to one empty string. A piece starting with '@@' continues the previous
line (e.g. '　' + '@@©' + '@@1995 HUDSON SOFT'; the © and ㈱ pieces live outside the pool, at RAM 0x451B4/0x451B9).
Nothing else points into the pool, so it is rebuilt with English (ASCII, 8 px; roles/names indented 2/6 full-width
spaces instead of 4/8, as English is longer in bytes)
and every table pointer is moved; the line count, and so the timing, is unchanged.
Names are given name first. Readings not confirmed by a published source are marked # REVIEW."""
import struct
import sys

BASE, RAM = 0x1F2000, 0x40000
POOL = (0x1F4BD0, 0x1F5333)
TABLE = (0x1F6E9C, 0x1F71B0)
KABU = 0x451B9                      # '@@㈱' (Co., Ltd.): replaced by an empty continuation '@@'
WIDTH = 256                         # screen width in pixels; full-width 12 px, ASCII 8 px

EN = {
    '自来也': 'Ziria', '岩田　光央': 'Mitsuo Iwata',
    '戦国卍丸': 'Sengoku Manjimaru', '伊倉　一寿': 'Kazuhisa Ikura',
    'カブキ団十郎': 'Kabuki Danjuro', '山口　勝平': 'Kappei Yamaguchi',
    '絹': 'Kinu', '井上　あずみ': 'Azumi Inoue',
    '綱手': 'Tsunade', '江森　浩子': 'Hiroko Emori',
    'マントー／菊五郎': 'Mantou / Kikugoro', '千葉　繁': 'Shigeru Chiba',
    '猫姫': 'Nekohime', '折笠　愛': 'Ai Orikasa',
    'タマ': 'Otama', '小桜　エツ子': 'Etsuko Kozakura',
    'カンビエ': 'Kanpie', '永井　一郎': 'Ichiro Nagai',
    'ヨミ': 'Yomi', '池田　秀一': 'Shuichi Ikeda',
    'ナレーション': 'Narrator', '吉田　信幸': 'Nobuyuki Yoshida',         # REVIEW reading
    '製作総指揮': 'Executive Producer', '工藤　裕司': 'Yuji Kudo',
    '総監修': 'General Supervisor', '広井　王子': 'Oji Hiroi',
    'プロデューサー': 'Producers', '和気　正則': 'Masanori Wake', '小林　正樹': 'Masaki Kobayashi',
    'ディレクター': 'Directors', '小崎　整': 'Hitoshi Ozaki',              # REVIEW reading
    '家入　多佳文': 'Takafumi Ieiri',
    'キャラクターデザイン': 'Character Design', '辻野　寅次郎': 'Torajiro Tsujino',
    '企画': 'Planning', '小沢　一成': 'Kazunari Ozawa', '平井　隆之': 'Takayuki Hirai',
    'グラフィック': 'Graphics', '沼宮内　純也': 'Junya Numakunai',      # REVIEW reading
    '市川　正樹': 'Masaki Ichikawa', '押江　孝信': 'Takanobu Oshie',  # REVIEW reading
    'プログラム': 'Programming', 'Ｄ．ＨＡＮＡＷＡ': 'D. Hanawa',
    '作曲': 'Music', '根岸　貴幸': 'Takayuki Negishi',
    'サウンドプロデューサー': 'Sound Producers', '笹川　敏幸': 'Toshiyuki Sasagawa', '三井　啓介': 'Keisuke Mitsui',
    'サウンドディレクター': 'Sound Director', '斉藤　裕二': 'Yuji Saito',
    'ＰＳＧプログラム': 'PSG Programming', '坂本　慎一': 'Shinichi Sakamoto',
    '渡辺　人': 'Hitoshi Watanabe',                                     # REVIEW reading
    'サウンドエンジニア': 'Sound Engineer', '成田　修': 'Osamu Narita',
    'アニメーション製作': 'Animation Production', '@@東京ムービー新社': '@@Tokyo Movie Shinsha',
    'スペシャルサンクス': 'Special Thanks', '安井　一徳': 'Kazunori Yasui',  # REVIEW reading
    '滝本　利昭': 'Toshiaki Takimoto', '白水　薫里': 'Kaori Shiramizu',  # REVIEW reading
    '松本　建太': 'Kenta Matsumoto', '角谷　篤志': 'Atsushi Kadoya',     # REVIEW reading
    '佐々木　伸': 'Shin Sasaki', '河野　亮太': 'Ryota Kono', '藤原　伸介': 'Shinsuke Fujiwara',
    '中村　充': 'Mitsuru Nakamura', '五井　智久': 'Tomohisa Goi', '松本　智之': 'Tomoyuki Matsumoto',
    '@@オムニバス・ジャパン': '@@Omnibus Japan', '@@現': '@@Gen Co., Ltd.',
    '著作製作': 'Copyright', 'ＫＹＯＮ　ＫＹＯＮ': 'KYON KYON',
}
KEEP = {'ＣＡＳＴ', 'ＳＴＡＦＦ','@@1995　ＨＵＤＳＯＮ ＳＯＦＴ', '@@1989,1995 ＲＥＤ', ''}


def px(s):
    return sum(8 if c.isascii() else 12 for c in s)


def translate(jp):
    body = jp.lstrip('　'); indent = jp[:len(jp) - len(body)]
    if body == '' and len(indent) == 7:
        return indent[:6]           # indent piece of the company lines ('@@' + name follow): align with the names
    if body in KEEP:
        return jp
    en = indent[:max(len(indent) - 2, 0)] + EN[body] if len(indent) in (4, 8) else indent + EN[body]   # KeyError = untranslated
    # roles (4 full-width spaces) and names (8) move 24 px left: room for the longer English names, same 48 px offset
    assert en.encode('ascii', 'ignore') and px(en) <= WIDTH, (en, px(en))
    return en


def main():
    d = open(sys.argv[1], 'rb').read(); out = bytearray(d)
    ram = lambda t: t - BASE + RAM
    # old pool strings
    old = {}; p = POOL[0]
    while p < POOL[1]:
        q = d.index(b'\0', p); old[ram(p)] = d[p:q].decode('shift_jis'); p = q + 1
    # new pool, deduplicated, in the original order
    pool = bytearray(); where = {}; moved = {}
    for a, jp in old.items():
        en = translate(jp).encode('shift_jis')
        if en not in where:
            where[en] = ram(POOL[0]) + len(pool); pool += en + b'\0'
        moved[a] = where[en]
    where[b'@@'] = ram(POOL[0]) + len(pool); pool += b'@@\0'
    assert len(pool) <= POOL[1] - POOL[0], ('credits do not fit', len(pool), POOL[1] - POOL[0])
    out[POOL[0]:POOL[1]] = pool + bytes(POOL[1] - POOL[0] - len(pool))
    n = 0
    for t in range(TABLE[0], TABLE[1], 4):
        v = struct.unpack_from('<I', d, t)[0]
        if v in moved:
            struct.pack_into('<I', out, t, moved[v]); n += 1
        elif v == KABU:
            struct.pack_into('<I', out, t, where[b'@@']); n += 1
        else:
            assert v in (0, 0x451B4), hex(v)    # 0 = the zero words between the first entries; '@@©' is kept
    print('credits: %d table entries repointed, pool %d of %d bytes' % (n, len(pool), POOL[1] - POOL[0]))
    open(sys.argv[2], 'wb').write(out)


if __name__ == '__main__':
    main()
