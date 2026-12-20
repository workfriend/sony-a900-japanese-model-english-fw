"""Make the release zip: this repo at HEAD plus the fwtool.py submodule (with its MIT LICENSE.txt), so users don't need
git or submodules. No Sony firmware is included.

    python tools/make_release.py v1.0.0          -> dist/sony-a900-japanese-model-english-fw-v1.0.0.zip"""
import io, os, subprocess, sys, tarfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = 'sony-a900-japanese-model-english-fw'
SKIP = ('.github/', '.gitmodules', '.gitignore')

def archive(path):
    tar = subprocess.run(['git', '-C', path, 'archive', '--format=tar', 'HEAD'], check=True, capture_output=True).stdout
    return tarfile.open(fileobj=io.BytesIO(tar))

def main():
    version = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)
    prefix = f'{NAME}-{version}/'
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    out = os.path.join(ROOT, 'dist', f'{NAME}-{version}.zip')
    sources = [(ROOT, ''), (os.path.join(ROOT, 'tools', 'fwtool.py'), 'tools/fwtool.py/')]
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for path, sub in sources:
            t = archive(path)
            for m in t.getmembers():
                if not m.isfile() or (sub == '' and m.name.startswith(SKIP)):
                    continue
                info = zipfile.ZipInfo(prefix + sub + m.name, date_time=(2026, 12, 20, 0, 0, 0))
                info.external_attr = (m.mode & 0o777 | 0o100000) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, t.extractfile(m).read())
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
    assert prefix + 'tools/fwtool.py/LICENSE.txt' in names, 'fwtool license missing'
    assert prefix + 'build.py' in names and prefix + 'LICENSE' in names
    assert not any(n.lower().endswith(('.app', '.str', '.exe')) for n in names), 'Sony file in release!'
    print(f'{out}  ({len(names)} files, {os.path.getsize(out)} bytes)')

if __name__ == '__main__':
    main()
