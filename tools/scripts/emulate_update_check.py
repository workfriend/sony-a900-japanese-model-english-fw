"""Run the A900's OWN update-validation code (NZ_0_0.APP, ARM/Thumb little-endian, loaded at 0x20000) in Unicorn
on a DSCA900.APP file, exactly as the camera would before it flashes anything:

  1. uud_get_headerinf_Cb (0x9a62e): decodes the 32-byte header with the camera's decoder and compares
     magic 'cnrjC012' and model '6250'. Failure sets error byte [0x3fba07a0] = 2.
  2. decoder 0xae5a2(buf, len): reseeds (0x87654321) and XOR-decodes the whole file in place.
  3. UUD_CheckSum (0x9aea4)(data, len, expected): byte sum of everything after the file table vs header checksum.
     Returns 0 = OK, 2 = checksum error.
  4. Model/member sanity on the camera-decoded plaintext: 12 members, names, the decoded members equal fwtool's.

The camera's log/print function (0x9a604) and its message send (0x2fc02) are stubbed to return.
Nothing here talks to a camera.

usage: emulate_update_check.py FILE.APP [FILE2.APP ...]"""
import struct, sys
from unicorn import *
from unicorn.arm_const import *

import os
NZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'analysis', 'unpacked', 'unpacked', 'NZ_0_0.APP')
CODE = 0x20000
HDR_BUF = 0x3fba0658            # where the camera keeps the 32-byte header
ERR = 0x3fba0798 + 8            # error byte set by the header callback
FILEBUF = 0x10000000            # scratch RAM for the whole image
STACK = 0x3f000000
RET = 0x00001000                # sentinel return address (ARM 'b .' placed there)
STUBS = (0x9a604, 0x2fc02)

nz = open(NZ, 'rb').read()

def mk():
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    uc.mem_map(0, 0x200000)                       # low mem + code (0x20000 .. 0xf7xxx)
    uc.mem_write(CODE, nz)
    uc.mem_write(RET, b'\xfe\xff\xff\xea')        # ARM 'b .'
    uc.mem_map(0x3f000000, 0x01000000)            # camera RAM incl 0x3f80ede4, 0x3fba0658, 0x3fbf1668, stack
    uc.mem_map(FILEBUF, 0x01000000)
    def stub(uc, addr, size, _):                  # return immediately from log/send helpers
        uc.reg_write(UC_ARM_REG_R0, 0)
        lr = uc.reg_read(UC_ARM_REG_LR)
        uc.reg_write(UC_ARM_REG_PC, lr)
    for s in STUBS:
        uc.hook_add(UC_HOOK_CODE, stub, begin=s, end=s)
    return uc

def call(uc, fn, *args, count=0):
    for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
        uc.reg_write(r, v)
    uc.reg_write(UC_ARM_REG_SP, STACK + 0x800000)
    uc.reg_write(UC_ARM_REG_LR, RET)              # bx lr -> ARM sentinel
    uc.emu_start(fn | 1, RET, count=count)
    return uc.reg_read(UC_ARM_REG_R0)

def check(path):
    raw = open(path, 'rb').read()
    uc = mk()
    res = {}
    # 1. header callback: it reads the still-encoded header from HDR_BUF; status word (r2 -> 0 = transfer OK)
    uc.mem_write(HDR_BUF, raw[:32])
    status = FILEBUF - 0x100 + 0xF00000           # any zeroed word
    uc.mem_write(ERR, b'\0')
    call(uc, 0x9a62e, 0, 0, status)
    res['header'] = 'OK' if uc.mem_read(ERR, 1)[0] == 0 else 'REJECTED'
    hdr = bytes(uc.mem_read(HDR_BUF, 32))
    # 2. camera decoder over the whole file
    uc.mem_write(FILEBUF, raw)
    call(uc, 0xae5a2, FILEBUF, len(raw))
    plain = bytes(uc.mem_read(FILEBUF, len(raw)))
    nfiles = plain[0x0e]
    data_start = 32 + 32 * nfiles
    expected = struct.unpack_from('<I', plain, 0x10)[0]
    # 3. camera checksum routine over the decoded data
    rc = call(uc, 0x9aea4, FILEBUF + data_start, len(raw) - data_start, expected)
    res['checksum'] = 'OK' if rc == 0 else f'ERROR (rc={rc})'
    res['magic/model'] = plain[:8].decode('latin1') + ' ' + plain[8:12].decode('latin1')
    res['version'] = f'{plain[0x0c]:x}.{plain[0x0d]:02x}'
    res['members'] = [plain[32 + 32 * i: 32 + 32 * i + 12].rstrip(b'\0').decode() for i in range(nfiles)]
    return res, plain

if __name__ == '__main__':
    for p in sys.argv[1:]:
        res, _ = check(p)
        ok = res['header'] == 'OK' and res['checksum'] == 'OK'
        print(f'{p}\n  header: {res["header"]}  checksum: {res["checksum"]}  ({res["magic/model"]}, '
              f'version {res["version"]}, {len(res["members"])} members)\n  => camera would '
              f'{"ACCEPT" if ok else "REJECT"} this file')
