"""Parse E1_A_0.STR: 22 language tables of (ptr,ptr,ptr) entries, strings UTF-16BE."""
import struct, sys

BASE = 0x9ff60000
d = open(sys.argv[1], 'rb').read()
tables = struct.unpack('>22I', d[0x20:0x78])
STRIDE = tables[1] - tables[0]
NENT = STRIDE // 12


def rd(ptr):
    o = ptr - BASE
    if not (0 <= o < len(d)):
        return None
    e = o
    while e + 1 < len(d) and d[e:e + 2] != b'\0\0':
        e += 2
    return d[o:e]


def show(b):
    if b is None:
        return '<oob>'
    cs = struct.unpack('>%dH' % (len(b) // 2), b)
    return ''.join(chr(c) if (0x20 <= c < 0x7f or 0xa0 <= c < 0x250 or 0x370 <= c < 0x530) else '\\u%04x' % c for c in cs)


def entry(t, i):
    return struct.unpack('>3I', d[tables[t] - BASE + 12 * i: tables[t] - BASE + 12 * i + 12])


if __name__ == '__main__':
    print('stride %#x -> %d entries/table' % (STRIDE, NENT))
    idx = [int(a, 0) for a in sys.argv[2:]] or [0, 1, 2, 100]
    for i in idx:
        print('--- entry', i)
        for t in range(22):
            p = entry(t, i)
            print('  lang%2d' % t, ' | '.join(show(rd(x)) for x in p if x))
