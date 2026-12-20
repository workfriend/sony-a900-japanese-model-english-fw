# English menus for the Japanese-model Sony α900 (DSLR-A900)

[![build](https://github.com/workfriend/sony-a900-japanese-model-english-fw/actions/workflows/build.yml/badge.svg)](https://github.com/workfriend/sony-a900-japanese-model-english-fw/actions/workflows/build.yml)

The Japan-model A900 only offers Japanese. Sony ships **one firmware worldwide**, and it already contains English and
20 other languages; the JP body just hides the Language menu. This project points the camera's Japanese text slot at
the English text that's already in Sony's own firmware. The result is an A900 that boots in English, built only from
Sony's Ver.2.00 update.

**Status:** works. Tested on a JP A900 with firmware 2.00 (December 2026).

<p align="center">
  <img src="images/menu-setup-1.jpg" width="49%" alt="Setup menu 1 in English on a Japanese-model A900">
  <img src="images/menu-custom-1.jpg" width="49%" alt="Custom menu 1 in English">
</p>
<p align="center">
  <img src="images/white-balance.jpg" width="32%" alt="White balance screen in English">
  <img src="images/iso-sensitivity.jpg" width="32%" alt="ISO sensitivity screen in English">
  <img src="images/message-cover-open.jpg" width="32%" alt="Cover open message in English">
</p>

> **Disclaimer.** Flashing firmware always carries some risk. This has been tested on one camera. You use it at your
> own risk. Sony doesn't support this.

## What changes (and what doesn't)

| | |
|---|---|
| Changed | In the text file `E1_A_0.STR`: the Japanese pointer table (459 × 12 bytes) now equals the English table, plus that file's own version word (`0x02000000` → `0x02000001`) |
| Unchanged | All program code, the boot loader, the updater, the second CPU, every other part of the firmware, all strings |
| Version shown | Still **Ver.2.00** under MENU → DISP. The camera reads it from inside the firmware, not from the update file's label |
| Language menu | Still hidden (JP body). "Japanese" is now simply English |
| Region behaviour | Unchanged (date format, video output defaults, …) |

## Build

You need:

- **Python 3.9 or newer**
- **Git**
- Sony's **DSLR-A900 Firmware Update Ver.2.00** (`DSLRA900v20.exe`)
  - It's free from Sony's support site.
  - The Japanese and international downloads are the same file.
  - The `.exe` is only unpacked, never run, so the build works on any OS.

### Get the code

**Easiest:** download `sony-a900-japanese-model-english-fw-v1.0.0.zip` from the
[latest release](https://github.com/workfriend/sony-a900-japanese-model-english-fw/releases/latest) and unzip it.
fwtool is already included (with its MIT license), and you don't need git.

> [!IMPORTANT]
> **GitHub's green "Code → Download ZIP" button doesn't work.** That ZIP leaves out
> [fwtool.py](https://github.com/ma1co/fwtool.py), which this project includes as a git submodule, so the build stops.
> Use the release zip above, or clone with `git clone --recurse-submodules`. If you already cloned without it, run
> `git submodule update --init`.

With the release zip, skip the `git clone` and `cd` lines below and run the rest inside the unzipped folder.

### macOS / Linux

```sh
git clone --recurse-submodules https://github.com/workfriend/sony-a900-japanese-model-english-fw.git
cd sony-a900-japanese-model-english-fw
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build.py /path/to/DSLRA900v20.exe
```

### Windows (PowerShell)

```powershell
git clone --recurse-submodules https://github.com/workfriend/sony-a900-japanese-model-english-fw.git
cd sony-a900-japanese-model-english-fw
py -3 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python build.py C:\path\to\DSLRA900v20.exe
```

Replace the path with wherever you saved Sony's download.

Every push is built automatically on Windows, macOS and Linux (see the badge above). Each run downloads Sony's
updater from Sony's own server and checks that the result matches the camera-tested files.

`build.py` does the following:

1. Unpacks Sony's updater and verifies it's the genuine 2.00 image.
2. Decrypts and unpacks the firmware with [ma1co/fwtool.py](https://github.com/ma1co/fwtool.py).
3. Proves the repacker round-trips Sony's file **byte-for-byte**.
4. Builds the three files.
5. Checks them against the SHA-256 of the files that were tested on the camera (`SHA256SUMS.tested`). It stops if
   anything differs.
6. Runs the **camera's own validation code** and **version gate** in an emulator.

| File | Content | Label |
|---|---|---|
| `build/release/1-dryrun-sony-v201.APP` | Sony 2.00, untouched (only the label differs) | 2.01 |
| `build/release/2-english-v202.APP` | English | 2.02 |
| `build/release/3-rollback-sony-v203.APP` | Sony 2.00, untouched (only the label differs) | 2.03 |

## Flash

This is Sony's normal card-based procedure.

1. Use a **real CF card**, not an SD-to-CF adapter. **Format it in the camera:** ▶ → MENU → フォーマット.
   Set Setup menu 2 → メモリーカード = CF.
2. Copy **one** file to the card root, renamed exactly **`DSCA900.APP`**. Nothing else should be on the card.
   Eject the card properly.
   - Check the real file name. Windows (with "hide extensions" on) and macOS Finder can quietly turn it into
     `DSCA900.APP.APP` or `DSCA900.APP.app`. The camera then ignores it and boots normally.
3. Use a full battery or the AC adapter. Camera off, card in. **Hold MENU and slide POWER on.** Keep holding MENU
   until the confirmation screen appears.
4. Check it reads **2.00 → 2.0x**, then choose OK (実行). Wait for "update completed"; the camera restarts by itself.
   Don't power off during the update.
5. Delete `DSCA900.APP` from the card (or reformat it).

It's recommended to do the **dry run (2.01) first.** It changes nothing visible, and it proves the whole chain works on
your body. Then flash English (2.02).

### Rollback (in theory: not yet tested on a camera)

The author's camera is happily running English and hasn't been rolled back. This is how a rollback should work, based on
the camera's own code:

1. Flash `3-rollback-sony-v203.APP` with the same steps as above.
2. Check the screen reads **2.00 → 2.03**, then choose OK.

Why it should work:

- **The camera accepts the file.** It still reports **2.00**, because the version comes from inside the firmware, and
  English doesn't change that. The camera only accepts a newer label, and 2.03 is newer.
- **The updater really rewrites the text.** It only rewrites a part whose own version differs from what's in the
  camera. The English text carries `0x02000001` and the rollback carries Sony's original `0x02000000`. Those differ,
  so Sony's original text goes back in. Everything else in the rollback is Sony's 2.00 unchanged, so it's skipped as
  identical.
- The rollback passes the same emulated camera checks as the files that were flashed.

You can't use Sony's own 2.00 file for this. The camera refuses the same or an older label, which is why the rollback
is labelled 2.03. Any later re-flash needs a higher label again (2.04, …). Set it with `repack.py --version=`.

## Other languages

**Scope:** this project is a proof of concept for **English**. Sony's firmware carries **22 language tables**, and the
same method should work for any of them. If you want another language, use this project as a starting point. An
untested prompt for an AI coding agent is in [`addendum/AI_AGENT_PROMPT.md`](addendum/AI_AGENT_PROMPT.md).

Languages in `E1_A_0.STR`, by table number:

| Table | Language | Table | Language | Table | Language |
|---|---|---|---|---|---|
| 0 | English | 8 | Chinese, Simplified (probably) | 16 | Czech |
| 1 | Japanese (the slot a JP body shows) | 9 | Portuguese | 17 | Hungarian |
| 2 | French | 10 | Korean (probably) | 18 | Swedish |
| 3 | Italian | 11 | Chinese, Traditional (probably) | 19 | Norwegian |
| 4 | German | 12 | right-to-left script, probably Arabic | 20 | Danish |
| 5 | Spanish | 13 | right-to-left script, probably Persian | 21 | Finnish |
| 6 | Dutch | 14 | probably Thai | | |
| 7 | Russian (probably) | 15 | Polish | | |

Only English has been tested.

- **Latin-alphabet languages** (French, German, Spanish, Nordic, and so on) should behave the same as English.
- **Non-Latin scripts** use separate font pages. Nobody has checked whether the Japanese setting draws them correctly.
- **Right-to-left scripts** may also need layout support that the Japanese setting doesn't have.

## How it works (short)

Details, addresses and the full log are in [`analysis/findings.md`](analysis/findings.md).

- **Container:**
  - `DSCA900.APP` is XORed with a keystream (fwtool's `cryptXor55`, seed `0x87654321`).
  - A 32-byte header (`cnrjC012`, model `6250`, version, checksum) is followed by a file table and 12 parts.
  - The checksum is a plain byte sum of the data. There's no signature.
- **The camera's file check:** the NZ processor's update module (`NZ_0_0.APP`, ARM) decodes the header and checks
  only the magic, the model and the checksum.
- **Version gate:** the main CPU (`E1_2_0.APP`, MIPS, at `0x9fc98a54`) allows an update **only if the file label is
  newer** than the version the camera reports.
- **Per-part skip:** the updater (`E1_0_1.UP2`) rewrites a part **only if that part's own version differs** from flash.
  - For the text file that's the word at offset 8.
  - Without bumping it, the update "succeeds" but the text is skipped. That was the first attempt's result.
- **Language lookup** (`0x9fd5abf4`): language id 0 (Japanese) maps to table 1 in `E1_A_0.STR`. That table is the one
  this build points at the English strings.

### Tools

| Script | Purpose |
|---|---|
| `tools/scripts/repack.py` | Replaces parts and re-encrypts; sets the header label (`--version=`) |
| `tools/scripts/make_english_str.py` | Builds the patched text file |
| `tools/scripts/emulate_update_check.py` | Runs the camera's NZ header / decode / checksum routines (Unicorn) |
| `tools/scripts/emulate_version_gate.py` | Runs the main CPU's version gate |
| `tools/scripts/str_tables.py` | Dumps any entry in all 22 language tables |
| `tools/scripts/emu.py`, `boot.py`, `mips.py` | Main-CPU emulator harness and disassembly helpers |

## License

This project's own code and docs are released into the public domain under [The Unlicense](LICENSE): do whatever you
want with them. [fwtool.py](https://github.com/ma1co/fwtool.py) (linked as a submodule) keeps its own MIT license, and
the Python libraries keep theirs. No Sony firmware is included.

## Credits

Full list, with thanks, in [CREDITS.md](CREDITS.md):

- [u/leica0000](https://www.reddit.com/user/leica0000) on Reddit, for the idea.
- [ma1co/fwtool.py](https://github.com/ma1co/fwtool.py): the Sony firmware format and its encryption. This project is
  built on it.
- [Unicorn Engine](https://www.unicorn-engine.org) and [Capstone](https://www.capstone-engine.org): emulating and
  disassembling the camera's code.
- PyCryptodome, PyYAML, Python, and libarchive/bsdtar (used during the research).
- Sony's own firmware and update instructions.
- Built with Claude Code (Anthropic), with an assist from Google Gemini.

Sony and α are trademarks of Sony Group Corporation. This project is not affiliated with Sony.
No Sony firmware is included in this repository.
