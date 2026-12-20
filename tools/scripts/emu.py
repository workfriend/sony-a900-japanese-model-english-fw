"""Unicorn harness for the A900 main CPU firmware (MIPS32 BE).

Runs entirely in memory on this Mac. Nothing here talks to a camera.
Kseg0/kseg1 virtual addresses are translated by Unicorn to physical (strip top 3 bits).
"""
import struct, sys
from unicorn import *
from unicorn.mips_const import *

import os
U = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'analysis', 'unpacked', 'unpacked') + os.sep
APP_VA, STR_VA = 0x9fc10004, 0x9ff60000


def phys(va):
    return va & 0x1fffffff


class Emu:
    def __init__(self, trace_mmio=False):
        mu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 + UC_MODE_BIG_ENDIAN)
        self.mu = mu
        # flash window, RAM (0x87e00000..0x88000000), and IO (0xa8000000..)
        mu.mem_map(0x1f000000, 0x01000000)          # 0x9f000000-0x9fffffff
        mu.mem_map(0x00000000, 0x08000000)          # all RAM low 128M (incl 0x87e.., 0x87f8 stack)
        mu.mem_map(0x08000000, 0x00100000)          # 0xa8000000 IO, stubbed as RAM
        self.app = open(U + 'E1_2_0.APP', 'rb').read()
        self.str = open(U + 'E1_A_0.STR', 'rb').read()
        mu.mem_write(phys(APP_VA), self.app)
        mu.mem_write(phys(STR_VA), self.str)
        self.mmio = []
        if trace_mmio:
            mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, self._io, begin=0x08000000, end=0x080fffff)
        mu.hook_add(UC_HOOK_MEM_UNMAPPED, self._unmapped)
        self.unmapped = []

    def _io(self, mu, access, addr, size, value, _):
        self.mmio.append((mu.reg_read(UC_MIPS_REG_PC), access, addr | 0xa0000000, size, value))

    def _unmapped(self, mu, access, addr, size, value, _):
        self.unmapped.append((mu.reg_read(UC_MIPS_REG_PC), access, addr, size))
        return False

    def r32(self, va):
        return struct.unpack('>I', self.mu.mem_read(phys(va), 4))[0]

    def w32(self, va, v):
        self.mu.mem_write(phys(va), struct.pack('>I', v & 0xffffffff))

    def call(self, fn, args=(), sp=0x87f7f000, gp=0x87e2e400, max_insn=2_000_000):
        """Call a function; returns v0. ra points at a sentinel that stops emulation."""
        mu = self.mu
        SENT = 0x9f000000
        mu.mem_write(phys(SENT), b'\x00\x00\x00\x00')
        regs = [UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3]
        for r, v in zip(regs, args):
            mu.reg_write(r, v & 0xffffffff)
        mu.reg_write(UC_MIPS_REG_SP, sp)
        mu.reg_write(UC_MIPS_REG_GP, gp)
        mu.reg_write(UC_MIPS_REG_RA, SENT)
        mu.emu_start(fn, SENT, count=max_insn)
        return mu.reg_read(UC_MIPS_REG_V0)
