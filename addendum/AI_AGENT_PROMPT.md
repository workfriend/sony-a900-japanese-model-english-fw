# Prompt: put another language into a Japanese-model Sony DSLR-A900

This project's scope is **English**. This file is a starting point if you want a different language from Sony's
tables, using an AI coding agent (Claude Code, Codex, Cursor, …). **This prompt itself is untested.** Treat the agent's
output like any firmware change: verify it, and flash at your own risk.

Copy everything below the line into your agent, from the root of this repository. Replace `<LANGUAGE>` and
`<TABLE>` with values from the table in the README.

---

You are working in a clone of `sony-a900-japanese-model-english-fw`. It makes a Japanese-market Sony DSLR-A900 show
English menus by pointing the camera's Japanese text table at the English one, inside Sony's own Ver.2.00 firmware.
Your task: **produce the same thing for `<LANGUAGE>` (string table `<TABLE>`)**, without breaking the English build.

## Read first

- `README.md`: what the project does, the build, the flashing steps and the rollback.
- `analysis/findings.md`: the full investigation, with addresses.
- `tools/scripts/make_english_str.py`: the patch. `tools/scripts/repack.py`: the container.
- `build.py`: the build and all its checks. `SHA256SUMS.tested`: the camera-tested English outputs.

## Facts you can rely on (verified against the camera's code and on a real camera)

1. `DSCA900.APP` is an XOR-encrypted container: fwtool `cryptXor55`, seed `0x87654321`.
   - The 32-byte header is little-endian: magic `cnrjC012`, model `6250`, version major at byte 0x0c and minor at
     0x0d, then the checksum.
   - The checksum is the byte sum of everything after the 12-entry file table.
   - `repack.py` already handles all of this and round-trips Sony's file byte-for-byte.
2. `E1_A_0.STR` is big-endian.
   - The header words are `0x00006758`, `0x00085100`, then a **version word at offset 8 (`0x02000000`)**.
   - At 0x20 there are 22 table pointers, base `0x9ff60000`, stride `0x1584`. Each table is 459 entries × 3 pointers to
     UTF-16BE, NUL-terminated strings.
   - Non-Latin languages use custom code pages (for example `0x10xx`/`0x30xx` for Japanese and `0x70xx` for
     extended Latin/Cyrillic), mixed with ASCII.
3. The main CPU's language lookup (`E1_2_0.APP`, MIPS, `0x9fd5abf4`) maps **language id 0 (Japanese) → table 1**.
   - A JP body's language is id 0, so whatever table 1 points to is what the camera shows.
   - English is also built into the main program, which doesn't matter here.
4. **The updater skips any part whose own version is unchanged.** For the text file that's the word at offset 8.
   - You MUST set it to a value that differs from both the camera's current one and the last one flashed.
   - English used `0x02000001`. Use something unique for `<LANGUAGE>`, for example `0x02000100 + <TABLE>`.
5. **The camera only installs a file whose header label is newer than the version it reports.** It reports 2.00
   whatever we flash, so any label above 2.00 works. Use a new label, for example 2.10.
6. Changing only the pointers in table 1 (plus the version word) keeps every string and all program code untouched.

## What to build

- Generalise `make_english_str.py`, or add `make_language_str.py`, so that table `<TABLE>` is copied over table 1.
  Set the version word as in fact 4. Keep the current English output **byte-identical**: `build.py` must still match
  `SHA256SUMS.tested`.
- Add an option to `build.py`, for example `--language <TABLE>`, that writes
  `build/release/2-<language>-v2xx.APP`.
- Reuse the existing checks on the new file:
  - `emulate_update_check.py` (the camera's own header / decoder / checksum code)
  - `emulate_version_gate.py` (current 2.00 → your label)
  - Run the language lookup in the emulator, as `findings.md` describes:
    - Load the patched STR at `0x9ff60000`.
    - Set `[0x87e233dc] = 0x9ff60000`.
    - Call `0x9fd5abf4` with `a0 = 0`.
    - Read the table pointer at `0x87ef81a4`.
    - Show that entries 1, 2 and 148 now come from table `<TABLE>`.
- Document the result in the README under "Other languages", including what wasn't tested.

## Rules

- **Never** commit or redistribute Sony firmware or anything built from it (`.APP`, `.STR`, `.exe`). The user supplies
  `DSLRA900v20.exe`.
- Don't flash anything, and don't tell the user to flash, until every check above passes and they've agreed.
- The rollback stays as it is: Sony content labelled 2.03 with text version `0x02000000`. If the user has already
  flashed a label ≥ 2.03, it needs a higher label. Explain this.
- Flag the open risks, especially for non-Latin and right-to-left scripts:
  - Whether the Japanese setting can draw the target script's font pages.
  - How longer strings fit the menus.
  - That nothing about the new language has been tested on a camera.
- Suggest the user does a dry run first (Sony content, new label) if they haven't flashed with this project before.
