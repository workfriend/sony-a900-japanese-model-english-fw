"""DSLR-A900 firmware (DSCA900.APP) repacker: replace member files in place and re-encrypt.

Format (from ma1co/fwtool.py sony/dslr.py): the whole file is XORed with the cryptXor55 keystream
(seed 0x87654321). Plaintext: 32-byte header 'cnrjC012', model, version, nFiles, checksum, size;
then nFiles x 32-byte entries (name[12], size, offset); then the member data.
checksum = byte sum (mod 2^32) of everything after the header and file table.

Replacements must keep the same size (the plan only rewrites pointers inside E1_A_0.STR), so the
file table, offsets and header 'size' stay untouched; only the checksum field is recomputed.

usage:
  repack.py ORIGINAL.APP OUT.APP [NAME=replacement_file ...] [--version=2.01]
With no replacements, OUT must come out byte-identical to ORIGINAL (round-trip self-test)."""
import hashlib, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'fwtool.py'))
from fwtool.sony import dslr

HDR, ENT = 32, 32

def decrypt(raw):
    f = dslr._findDecryptFunc(__import__('io').BytesIO(raw))
    assert f is not None, 'not a DSLR firmware file'
    little = f is dslr._decryptLittleEndian
    return bytearray(f(raw)), little

def parse(plain):
    magic, model, version, n, csum, size = struct.unpack_from('<8s4s2sBxII', plain, 0)
    assert magic == b'cnrjC012', magic
    files = {}
    for i in range(n):
        name, fsize, off = struct.unpack_from('<12sII', plain, HDR + ENT * i)
        files[name.rstrip(b'\0').decode()] = (off, fsize)
    return dict(model=model, version=version, n=n, csum=csum, size=size, files=files,
                data_start=HDR + ENT * n)

def checksum(plain, data_start):
    return sum(plain[data_start:]) & 0xffffffff

def repack(raw, repl, version=None):
    plain, little = decrypt(raw)
    info = parse(plain)
    assert checksum(plain, info['data_start']) == info['csum'], 'original checksum mismatch'
    for name, data in repl.items():
        off, size = info['files'][name]
        assert len(data) == size, f'{name}: size {len(data)} != {size} (size changes not supported)'
        plain[off:off + size] = data
    if version:                                   # header version: byte 0x0c major, 0x0d minor, shown '%x.%02x'
        major, minor = version.split('.')
        plain[0x0c], plain[0x0d] = int(major, 16), int(minor, 16)
    struct.pack_into('<I', plain, 0x10, checksum(plain, info['data_start']))
    out = dslr._decrypt(bytes(plain), little)
    return out, info, little

if __name__ == '__main__':
    src, dst, *pairs = sys.argv[1:]
    raw = open(src, 'rb').read()
    repl, version = {}, None
    for p in pairs:
        if p.startswith('--version='):
            version = p.split('=', 1)[1]; continue
        k, v = p.split('=', 1)
        repl[k] = open(v, 'rb').read()
    out, info, little = repack(raw, repl, version)
    open(dst, 'wb').write(out)
    # independent re-read with fwtool's own reader: checksum must verify, members must match
    plain2, _ = decrypt(out)
    import io
    fw = dslr.readDslrFirmware(io.BytesIO(bytes(plain2)))
    changed = []
    for name, part in fw.files:
        part_data = part.read() if hasattr(part, 'read') else bytes(part)
        off, size = info['files'][name]
        orig = decrypt(raw)[0][off:off + size]
        if part_data != orig:
            changed.append(name)
    print(f'model {info["model"]!r} version {info["version"]!r} files {info["n"]} {"LE" if little else "BE"} '
          f'checksum {struct.unpack_from("<I", plain2, 0x10)[0]:#010x} (fwtool verified)')
    print('changed members:', changed or 'none')
    print('identical to original:', out == raw)
    print('sha256', hashlib.sha256(out).hexdigest())
