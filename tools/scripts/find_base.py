"""Guess the load address of a big-endian MIPS blob by matching jal targets to function prologues."""
import struct, sys, collections

d = open(sys.argv[1], 'rb').read()
n = len(d) // 4
w = struct.unpack('>%dI' % n, d[:n * 4])

# prologue: addiu sp, sp, -imm  (0x27bdXXXX with negative imm)
prologues = set(i * 4 for i, x in enumerate(w) if (x >> 16) == 0x27bd and (x & 0x8000))
targets = [((x & 0x03ffffff) << 2) for x in w if (x >> 26) == 3]  # jal
print('prologues', len(prologues), 'jal', len(targets))

# region bits come from PC; consider low 28 bits only, try candidate bases aligned to 0x100
votes = collections.Counter()
plist = sorted(prologues)
tcount = collections.Counter(t & 0x0fffffff for t in targets)
for t, c in tcount.most_common(400):
    for p in plist:
        base = (t - p) & 0x0fffffff
        if base % 0x100 == 0:
            votes[base] += c
for base, v in votes.most_common(5):
    hit = sum(c for t, c in tcount.items() if ((t - base) & 0x0fffffff) in prologues)
    print('base low28 %#09x votes %d  jal->prologue hits %d / %d' % (base, v, hit, len(targets)))
