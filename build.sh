#!/usr/bin/env bash
# Build the A900 English-menu firmware from Sony's own DSLR-A900 Ver.2.00 updater.
#   usage: ./build.sh path/to/DSLRA900v20.exe
# Output: build/release/{1-dryrun-sony-v201,2-english-v202,3-rollback-sony-v203}.APP, each checked against the
# SHA-256 of the file that was tested on a real camera.
set -euo pipefail
cd "$(dirname "$0")"
EXE=${1:?usage: ./build.sh path/to/DSLRA900v20.exe}
PY=${PY:-tools/.venv/bin/python}
case "$PY" in /*) ;; *) PY="$PWD/$PY" ;; esac
U=analysis/unpacked/unpacked

[ -x "$PY" ] || { echo "make the venv first: python3 -m venv tools/.venv && tools/.venv/bin/pip install -r requirements.txt"; exit 1; }
[ -f tools/fwtool.py/fwtool.py ] || git submodule update --init

echo "== 1. extract DSCA900.APP from Sony's updater (LHa self-extractor, not executed)"
mkdir -p analysis/extracted
bsdtar -xf "$EXE" -C analysis/extracted DSCA900.APP
echo "5e3b0fe739105f162c6d0c0dcb4b3c23c053d7d163665d494935dec54e70d1a8  analysis/extracted/DSCA900.APP" | shasum -a 256 -c -

echo "== 2. decrypt + unpack (ma1co/fwtool.py)"
if [ ! -f $U/E1_A_0.STR ]; then
  (cd tools/fwtool.py && "$PY" fwtool.py unpack -f ../../analysis/extracted/DSCA900.APP -o ../../analysis/unpacked >/dev/null)
fi

echo "== 3. round-trip self-test: repacking the untouched image must be byte-identical"
mkdir -p build/release
$PY -I tools/scripts/repack.py analysis/extracted/DSCA900.APP build/roundtrip.APP | grep -q "identical to original: True"
echo "   OK"

echo "== 4. build"
$PY -I tools/scripts/make_english_str.py $U/E1_A_0.STR build/E1_A_0.english.STR
$PY -I tools/scripts/repack.py analysis/extracted/DSCA900.APP build/release/1-dryrun-sony-v201.APP --version=2.01 >/dev/null
$PY -I tools/scripts/repack.py analysis/extracted/DSCA900.APP build/release/2-english-v202.APP \
    E1_A_0.STR=build/E1_A_0.english.STR --version=2.02 >/dev/null
$PY -I tools/scripts/repack.py analysis/extracted/DSCA900.APP build/release/3-rollback-sony-v203.APP --version=2.03 >/dev/null

echo "== 5. must match the camera-tested files"
(cd build/release && shasum -a 256 -c ../../SHA256SUMS.tested)

echo "== 6. the camera's own validation code (emulated): header, decoder, checksum"
$PY -I tools/scripts/emulate_update_check.py build/release/*.APP
echo "== 7. the camera's version gate (emulated)"
$PY -I tools/scripts/emulate_version_gate.py 2.00 2.01 2.00 2.02 2.00 2.03 2.02 2.03 2.00 2.00
echo
echo "Done. Copy ONE file, renamed to DSCA900.APP, to the root of a CF card formatted in the camera. See README."
