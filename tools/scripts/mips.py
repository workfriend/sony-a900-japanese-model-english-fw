"""Helpers for the A900 main program (E1_2_0.APP), MIPS32 big-endian, loaded at 0x9fc10000."""
import struct
import capstone

import os
APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'analysis', 'unpacked', 'unpacked', 'E1_2_0.APP')
BASE = 0x9fc10004  # file offset 0 maps here (verified via jal targets + reset jump)
code = open(APP, 'rb').read()
N = len(code) // 4
W = struct.unpack('>%dI' % N, code[:N * 4])
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_BIG_ENDIAN)
md.detail = False


def dis(addr, count=40):
    off = addr - BASE
    for i in md.disasm(code[off:off + count * 4], addr):
        print('%08x: %-8s %s' % (i.address, i.mnemonic, i.op_str))


def find_lui(hi):
    """addresses of 'lui reg, hi'"""
    return [BASE + i * 4 for i, x in enumerate(W) if (x >> 26) == 0x0f and (x & 0xffff) == hi]


def find_abs(target):
    """lui/addiu|ori|lw|sw|lbu... pairs that materialise or access `target` within the next 8 insns."""
    hi = ((target + 0x8000) >> 16) & 0xffff
    lo = target & 0xffff
    out = []
    for a in find_lui(hi):
        i = (a - BASE) // 4
        rt = (W[i] >> 16) & 31
        for j in range(i + 1, min(i + 9, N)):
            x = W[j]
            if ((x >> 21) & 31) == rt and (x & 0xffff) == lo and (x >> 26) in (0x09, 0x0d, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2b):
                out.append((BASE + j * 4))
                break
    return out


def func_start(addr):
    """walk back to previous 'jr ra' (+delay slot) as a crude function start"""
    i = (addr - BASE) // 4
    while i > 0:
        if W[i - 2] == 0x03e00008:
            return BASE + i * 4
        i -= 1
    return BASE


def callers(fn):
    tgt = 0x0c000000 | ((fn >> 2) & 0x03ffffff)
    return [BASE + i * 4 for i, x in enumerate(W) if x == tgt]
