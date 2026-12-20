"""Build the A900 English-menu firmware from Sony's own DSLR-A900 Ver.2.00 updater.
Works on Windows, macOS and Linux (pure Python; Sony's .exe is unpacked, never run).

    python build.py path/to/DSLRA900v20.exe

Output: build/release/{1-dryrun-sony-v201,2-english-v202,3-rollback-sony-v203}.APP, each verified against the
SHA-256 of the file that was tested on a real camera (SHA256SUMS.tested)."""
import hashlib, importlib.util, io, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
FWTOOL = os.path.join(ROOT, 'tools', 'fwtool.py')
SCRIPTS = os.path.join(ROOT, 'tools', 'scripts')
SONY_SHA = '5e3b0fe739105f162c6d0c0dcb4b3c23c053d7d163665d494935dec54e70d1a8'   # DSCA900.APP inside Sony's 2.00 updater
EXTRACTED = os.path.join(ROOT, 'analysis', 'extracted', 'DSCA900.APP')
UNPACKED = os.path.join(ROOT, 'analysis', 'unpacked', 'unpacked')
RELEASE = os.path.join(ROOT, 'build', 'release')

def step(msg):
    print(f'\n== {msg}', flush=True)

def sha256(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()

def run(script, *args, capture=False):
    cmd = [sys.executable, '-I', os.path.join(SCRIPTS, script), *args]
    r = subprocess.run(cmd, capture_output=capture, text=True)
    if r.returncode:
        sys.exit(f'FAILED: {" ".join(cmd)}\n{r.stdout if capture else ""}{r.stderr if capture else ""}')
    return r.stdout if capture else ''

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    exe = sys.argv[1]
    if not os.path.isfile(os.path.join(FWTOOL, 'fwtool.py')):
        sys.exit('tools/fwtool.py is empty: clone with --recurse-submodules, or run: git submodule update --init')

    step("1. extract DSCA900.APP from Sony's updater (unpacked, not executed)")
    sys.path.insert(0, FWTOOL)
    spec = importlib.util.spec_from_file_location('fwtool_cli', os.path.join(FWTOOL, 'fwtool.py'))
    cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)
    buf = io.BytesIO()
    with open(exe, 'rb') as f:
        cli.unpackInstaller(f, buf)
    if hashlib.sha256(buf.getvalue()).hexdigest() != SONY_SHA:
        sys.exit("This isn't Sony's DSLR-A900 Ver.2.00 updater (DSCA900.APP checksum differs).")
    os.makedirs(os.path.dirname(EXTRACTED), exist_ok=True)
    open(EXTRACTED, 'wb').write(buf.getvalue())
    print('   Sony Ver.2.00 image verified')

    step('2. decrypt + unpack (ma1co/fwtool.py)')
    if not os.path.isfile(os.path.join(UNPACKED, 'E1_A_0.STR')):
        subprocess.run([sys.executable, 'fwtool.py', 'unpack', '-f', EXTRACTED,
                        '-o', os.path.join(ROOT, 'analysis', 'unpacked')],
                       cwd=FWTOOL, check=True, stdout=subprocess.DEVNULL)
    print('   OK')

    step('3. round-trip self-test: repacking the untouched image must be byte-identical')
    os.makedirs(RELEASE, exist_ok=True)
    out = run('repack.py', EXTRACTED, os.path.join(ROOT, 'build', 'roundtrip.APP'), capture=True)
    if 'identical to original: True' not in out:
        sys.exit('repacker round trip FAILED')
    print('   OK')

    step('4. build')
    english_str = os.path.join(ROOT, 'build', 'E1_A_0.english.STR')
    run('make_english_str.py', os.path.join(UNPACKED, 'E1_A_0.STR'), english_str)
    files = {
        '1-dryrun-sony-v201.APP': ['--version=2.01'],
        '2-english-v202.APP': [f'E1_A_0.STR={english_str}', '--version=2.02'],
        '3-rollback-sony-v203.APP': ['--version=2.03'],
    }
    for name, extra in files.items():
        run('repack.py', EXTRACTED, os.path.join(RELEASE, name), *extra, capture=True)

    step('5. must match the files tested on a real camera')
    expected = dict(reversed(line.split()) for line in open(os.path.join(ROOT, 'SHA256SUMS.tested')) if line.strip())
    bad = 0
    for name in files:
        ok = sha256(os.path.join(RELEASE, name)) == expected[name]
        bad += not ok
        print(f'   {name}: {"OK" if ok else "MISMATCH"}')
    if bad:
        sys.exit('Build does not match the camera-tested files. Do not flash.')

    step("6. the camera's own validation code (emulated): header, decoder, checksum")
    run('emulate_update_check.py', *[os.path.join(RELEASE, n) for n in files])
    step("7. the camera's version gate (emulated)")
    run('emulate_version_gate.py', '2.00', '2.01', '2.00', '2.02', '2.00', '2.03', '2.02', '2.03', '2.00', '2.00')

    print(f'\nDone. Files are in {RELEASE}')
    print('Copy ONE of them to the root of a CF card formatted in the camera, renamed to DSCA900.APP. See README.')

if __name__ == '__main__':
    main()
