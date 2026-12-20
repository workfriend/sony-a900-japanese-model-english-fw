# Findings

## 2026-12-19: firmware package
- `firmware/jp/DSLRA900v20.exe` and `firmware/us/DSLRA900v20.exe` are byte-for-byte identical.
  SHA-256 db90154d9c33479d3f3aad048fa5cdea011b5c01965ca23f08c52777c58d0e10
- Both download sources point to the same URL:
  https://ids.update.sony.net/DSLR/UUnXMtUM/DSLRA900v20.exe
  (the referrer was sony.jp for one and sony.com for the other). Sony ships one image worldwide.
- The exe is an LHa self-extractor. Extracted without running it (bsdtar), it contains one file:
  `DSCA900.APP`, 6,893,472 bytes, dated 2010-10-28.
  SHA-256 5e3b0fe739105f162c6d0c0dcb4b3c23c053d7d163665d494935dec54e70d1a8
- `DSCA900.APP` is encrypted or obfuscated: about 8.0 bits/byte entropy everywhere, no header, no strings.
- Weakness: in each 4-byte word, byte 3 (the MSB if the words are little-endian) is biased.
  Only 31.7% of those bytes are >= 0x80, against 50% at the other positions, and their entropy
  is 7.77 against 8.00. The cipher therefore works on 32-bit words and leaks structure, so it is
  probably not strong encryption such as AES. Decrypting it looks feasible.

## 2026-12-19: decrypted with ma1co's fwtool.py
- Tool: `tools/fwtool.py` (github.com/ma1co/fwtool.py @ cdba742), run from a local venv at `tools/.venv`.
  The DSLR format is a 32-bit XOR keystream (`cryptXor55`, seed 0x87654321), which explains the per-word bias.
- Command (run from `tools/fwtool.py`):
  `../.venv/bin/python fwtool.py unpack -f ../../analysis/extracted/DSCA900.APP -o ../../analysis/unpacked`
- Header `cnrjC012`, model 0x186A (6250), version 2.00, 12 files. Checksum OK.
  - AS_1_0.APP 256K, CA_0_0.D11, CA_3_0.APP 384K, NZ_0_0.APP 861K
  - E1_*: UP2 updater, BOO boot, APP 3.1M main program, **STR 390K strings**, BRD board config
  - E2_*: UP2, BOO, APP 1.4M (second processor)
- `E1_A_0.STR`: big-endian. Strings are UTF-16BE, NUL-terminated. Header words: 0x6758, 0x85100, 0x02000000.
  It has a 22-entry pointer table at 0x20 (base 0x9ff6xxxx, stride 0x1584).
  - Starting around 0x1c000 there is full **English** menu text ("Language", "Power save", "Video output", ...),
    then French, Dutch, Korean(?), Polish, Hungarian, Danish, Finnish, and more.
  - The region before that seems to use a custom (non-Unicode) character code, probably Japanese.
- **Conclusion:** the same image carries Japanese and all the international languages. The JP body
  hides them through a region/destination setting stored in the body, not in the firmware.

## 2026-12-20: English-in-the-Japanese-slot build (static only, camera not touched)
- E1_A_0.STR: 22 parallel tables, 459 entries x 3 big-endian pointers (base 0x9ff60000), stride 0x1584.
  Table 0 = English, table 1 = Japanese (codes 0x10xx kanji / 0x30xx kana, mixed with plain ASCII).
  Entry 148 = Language (globe glyph U+4289 + text); Japanese has it too (言語), the JP body just hides the menu row.
  5 entries have different line counts EN vs JP: 344, 405 (USB init), 364 (update completed), 369/436 (overheating).
- `tools/scripts/make_english_str.py`: copies table 0 over table 1. 1,403 bytes differ, all inside table 1
  (0x1608..0x2b8c). No strings, header or size changed.
  Output build/E1_A_0.english.STR sha256 b99999b3bb4830db51f02c82194a15665c09dbba76fd5a9d4c3a70bcfb60217f
- `tools/scripts/repack.py`: header fields are little-endian, keystream big-endian; checksum = byte sum of everything
  after the 12-entry file table. Round trip of the untouched image is BYTE-IDENTICAL (sha256 5e3b0fe7...).
- build/DSCA900-english.APP sha256 d7b52924f0f1d7db11120d9e3e0fd8987fa96c56ef873e379e09567fb28fd92f
  Re-unpacked with fwtool: checksum OK, 11 members identical, only E1_A_0.STR changed (== patched file).
- STR header word 0x6758 is not a plain byte/16/32-bit sum of the file; whether the main program checks STR at boot
  is still open.
- NOT flashed. Open: updater path (same-version reflash allowed? signature?), code check of the language index + any
  STR integrity check in E1_2_0.APP.

## 2026-12-20: emulated the camera's own update checks (Mac only)
- The update is card-based: the updater exe is only an LHa self-extractor. The camera's NZ processor (NZ_0_0.APP,
  ARM/Thumb LE at 0x20000; UUD_* "user update" module 0x9a600..0x9c700) reads DSCA900.APP from the card.
  - uud_get_headerinf_Cb 0x9a62e: decodes the 32-byte header (decoder 0xae5a2 = XOR55 seed 0x87654321) and checks
    only magic 'cnrjC012' and model '6250'.
  - UUD_CheckSum 0x9aea4: plain byte sum vs the header checksum. No signature anywhere.
- `tools/scripts/emulate_update_check.py` runs those camera routines in Unicorn:
  stock -> ACCEPT, English -> ACCEPT; 1 flipped byte -> REJECT (checksum rc=2); model 6251 -> REJECT (header).
  The camera decoder's output is identical to fwtool's decryption for both files.
- Version gate in the main CPU (E1_2_0.APP, MIPS) at 0x9fc98a54, after HiGetUpDateVersion (new, from file) and
  HiGetVersion (current, via trsvGetSRAM). Log line '[UPDATE] ErrCode=%x, OldVer=%x.%02x, NewVer=%x.%02x'.
  The update is offered ONLY if new > current (major, then minor). `tools/scripts/emulate_version_gate.py` runs that code:
  2.00->2.00 REFUSE, 2.00->2.01 ACCEPT, 2.01->2.00 REFUSE, 2.01->2.02 ACCEPT, 1.10->2.00 ACCEPT.
  (Note: 0x9fc98a8c is also the delay slot of the accept branch; the refuse marker is 0x9fc98a90.)
  => Same-version reflash and downgrade are refused. Sony stock 2.00 can't be reinstalled on a 2.00 camera.
- `repack.py --version=X.YY` sets header bytes 0x0c/0x0d. Built:
  - build/DSCA900-english-v201.APP sha256 4ae5aabdd348563256189cdd732b5cb13a1801753cced939583bec27d3ccacb1
  - build/DSCA900-stock-v202.APP (Sony content, only the version label is 2.02, the rollback)
    sha256 0ab54d0b9f63ca5530bcfc2eee0d32f95e6b5468d973524a603b0e57196f55cd
  Both: emulated camera check ACCEPT.
- Unknown: whether "current version" after a flash comes from the file header (then 2.01) or from inside the
  firmware (stays 2.00). Rollback 2.02 is accepted in both cases. Each later flash needs a higher number.

## 2026-12-20: release set (dry run first), copied to a card in /A900-FW (NOT the root)
- 1-dryrun-sony-v201: Sony content, only header byte 0x0d changed. sha256 3953ca23eb5a76e70d7e52ff84d593b0956ed3815901bb7a5963bc21dad101f0
- 2-english-v202: STR table 1 -> English. sha256 eee4c40bfc5abdbb03ba86398f2370abf7b391914a49dca9b27db4c64c425ec1
- 3-rollback-sony-v203: Sony content, only header byte 0x0d changed. sha256 78d762b29c403dd78ca02ff81a862868da6aca65a1705d5658f75914f85fb9f4
- All three pass the emulated NZ checks; the version gate accepts 2.00->2.01->2.02->2.03 in order (and 2.01->2.03).

## 2026-12-20: dry run flashed on the camera
- Ran 1-dryrun-sony-v201 (MENU+POWER, screen showed 2.00 -> 2.01, "update completed / restarts"). Afterwards
  MENU -> DISP still shows Ver.2.00.
- Code check: the MENU->DISP screen (0x9fc96e70, 'Ver.%x.%02x') calls HiGetVersion 0x9fc13d78, the SAME function the
  update gate uses for "current". So the current version comes from the firmware contents, not the file label, and stays
  2.00 with any of our builds. Any file labelled > 2.00 is accepted.

## 2026-12-20: English 2.02 flashed, but no English. Cause found: the updater skipped the STR area
- The flash completed, but menus stayed Japanese.
- The main CPU's language lookup (0x9fd5abf4) works like this:
  - Map @0x9fe4bad0: language id -> table index. id 0 (Japanese) -> table 1, id 1 (English) -> table 0.
  - Built-in tables @0x9fe4f63c: only English (idx 0 -> 0x9fe4bb2c, inside E1_2_0.APP) is built in.
  - Otherwise it uses STR, after checking the header words 0x6758 / 0x00085100. Word 0 is a magic number, not a checksum.
  - Emulated with the English STR, id 0 returns "Aspect ratio". So the plan was right.
- The updater E1_0_1.UP2 (loaded at 0x87000000) compares each area's own version and SKIPS areas whose version is unchanged:
  - Code at 0x870007d0, with a jump table by area type.
  - STR: current [flash STR+8] vs incoming [file STR+8]. beq -> skip, any difference -> rewrite.
  - Log text: 'STR ver : Current = ..., Incoming = ...', 'Skip'.
  - Our STR kept 0x02000000, so the STR area was skipped. (The dry run skipped every area, which was harmless.)
- Main firmware uses STR+8 only to record it: 0x9fc3a8a0 -> SenserWriteData(0x80, 0xEC, 4 bytes). It is never compared.
- Fix: make_english_str.py now also sets STR+8 = 0x02000001.
  - build/release/2-english-v202-strver.APP sha256 a0f751803df6c4663302f69853700d678df25cf937de1750860e8809851854d1
  - Emulated update check ACCEPT. Emulated lookup id 0 -> English.
- The rollback (3-rollback-sony-v203) carries Sony STR 0x02000000. That differs from 0x02000001, so it will rewrite STR back to stock.

## 2026-12-20: SUCCESS, English menus on the JP body
- Flashed 2-english-v202-strver (sha256 a0f75180...): screen showed 2.00 -> 2.02, update completed, and the camera
  restarted with English menus. The version shown is still 2.00 (MENU -> DISP).
- Rollback = 3-rollback-sony-v203 (Sony STR 0x02000000 differs from 0x02000001, so the STR area is rewritten).
