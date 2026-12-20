"""Make E1_A_0.STR whose Japanese table (index 1) points at the English strings (table 0).

Only the 459 x 12-byte pointer entries of table 1 change. No string bytes, no header, no size change.
usage: make_english_str.py ORIGINAL.STR OUT.STR"""
import hashlib, struct, sys

BASE = 0x9FF60000
src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read())
tables = struct.unpack('>22I', d[0x20:0x78])
stride = tables[1] - tables[0]
assert all(tables[i + 1] - tables[i] == stride for i in range(21)), 'tables not evenly spaced'
assert stride == 0x1584 and stride % 12 == 0
n = stride // 12
en, jp = tables[0] - BASE, tables[1] - BASE

# sanity: the tables are what we think (entry 1 = "Aspect ratio" in English, Language entry 148 has the globe glyph)
def s(ptr):
    o = ptr - BASE; e = o
    while d[e:e + 2] != b'\0\0': e += 2
    return d[o:e].decode('utf-16-be', 'replace')
assert s(struct.unpack_from('>I', d, en + 12)[0]) == 'Aspect ratio'
assert s(struct.unpack_from('>I', d, en + 12 * 148)[0]) == '\u4289Language'
assert s(struct.unpack_from('>I', d, jp + 12 * 148)[0]).startswith('\u4289')

orig = bytes(d)
d[jp:jp + stride] = orig[en:en + stride]
# The camera's updater (E1_0_1.UP2 @0x870008b0) SKIPS the STR area when the word at +8 equals the one in flash.
# Bump it so the area is actually rewritten. Main firmware only logs this word (SenserWriteData 0x80/0xEC).
assert struct.unpack_from('>I', d, 8)[0] == 0x02000000
struct.pack_into('>I', d, 8, 0x02000001)
diff = [i for i in range(len(d)) if d[i] != orig[i]]
assert diff and all(8 <= i < 12 or jp <= i < jp + stride for i in diff), 'change escaped table 1 / version word'
open(dst, 'wb').write(d)
print(f'{n} entries, table 1 @ {jp:#x}..{jp + stride:#x} now = table 0; {len(diff)} bytes differ, inside table 1 + STR version word 0x02000000 -> 0x02000001')
print('sha256', hashlib.sha256(d).hexdigest())
