"""Emulate boot of E1_2_0.APP until it leaves ROM or hits the instruction budget."""
from emu import *
from unicorn.mips_const import *
import mips, sys

def boot(budget=50_000_000, watch=None, verbose=True):
    e = Emu(); mu = e.mu
    mu.reg_write(UC_MIPS_REG_SP, 0x87f80000)
    pcs = []
    def blk(mu, addr, size, _):
        pcs.append(addr)
        if len(pcs) > 200000: del pcs[:100000]
        if not (0x9fc00000 <= addr < 0xa0000000 or 0x87e00000 <= addr < 0x88000000 or 0x80000000 <= addr < 0x80100000):
            mu.emu_stop()
    mu.hook_add(UC_HOOK_BLOCK, blk)
    hits = []
    if watch is not None:
        def w(mu, acc, addr, size, val, _):
            if size == 4 and (val & 0xffffffff) == watch:
                hits.append((mu.reg_read(UC_MIPS_REG_PC), addr | 0x80000000))
        mu.hook_add(UC_HOOK_MEM_WRITE, w, begin=0, end=0x07ffffff)
    try:
        mu.emu_start(0x9fd5a438, 0, count=budget)
    except UcError as ex:
        if verbose: print('stopped:', ex)
    if verbose:
        print('pc', hex(mu.reg_read(UC_MIPS_REG_PC)), 'last', [hex(p) for p in pcs[-10:]])
    return e, pcs, hits

if __name__ == '__main__':
    e, pcs, hits = boot(watch=0x9ff60000)
    print('STR base stored at:', [(hex(a), hex(b)) for a, b in hits[:10]])
