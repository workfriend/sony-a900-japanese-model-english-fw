"""Run the A900 main CPU's own update version gate (E1_2_0.APP, MIPS32 BE) in Unicorn.

At 0x9fc98a54 the updater has: [sp+7] = error from HiGetUpDateVersion, [sp+8],[sp+9] = CURRENT version
(major, minor; from HiGetVersion) and [sp+0xa],[sp+0xb] = NEW version from the card file. It logs
'[UPDATE] ErrCode=%x, OldVer=%x.%02x, NewVer=%x.%02x' and then branches:
   0x9fc98ac0 -> s1 = 1 : update offered
   0x9fc98a8c -> s1 = 0 : refused
The snippet only reads the stack and branches, so it runs standalone.

usage: emulate_version_gate.py [CUR NEW ...]   e.g. 2.00 2.01   (defaults: a table of cases)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from emu import Emu
from unicorn.mips_const import *

# REFUSE marker is the instruction AFTER 0x9fc98a8c: that address is also the delay slot of the accept branch
START, ACCEPT, REFUSE = 0x9fc98a54, 0x9fc98ac0, 0x9fc98a90

def ver(s):
    a, b = s.split('.')
    return int(a, 16), int(b, 16)

def gate(cur, new, err=0):
    e = Emu(); mu = e.mu
    sp = 0x87f80000
    mu.reg_write(UC_MIPS_REG_SP, sp)
    c, n = ver(cur), ver(new)
    mu.mem_write(sp & 0x1fffffff, bytes([0] * 7 + [err, c[0], c[1], n[0], n[1]]))
    result = []
    def hook(mu, addr, size, _):
        if addr in (ACCEPT, REFUSE):
            result.append(addr); mu.emu_stop()
    mu.hook_add(1 << 2, hook)                       # UC_HOOK_CODE
    mu.emu_start(START, 0, count=200)
    return 'ACCEPT' if result == [ACCEPT] else 'REFUSE' if result == [REFUSE] else f'?? {result}'

if __name__ == '__main__':
    args = sys.argv[1:]
    cases = list(zip(args[::2], args[1::2])) or [
        ('2.00', '2.00'), ('2.00', '2.01'), ('2.01', '2.00'), ('2.01', '2.02'),
        ('2.02', '2.01'), ('1.10', '2.00'), ('1.10', '2.01'), ('2.00', '1.10')]
    for cur, new in cases:
        print(f'camera at {cur}, card file {new}: {gate(cur, new)}')
    print(f'error flag set (2.00 -> 2.01): {gate("2.00", "2.01", err=1)}')
