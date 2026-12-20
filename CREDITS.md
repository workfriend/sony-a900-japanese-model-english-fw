# Credits

This project stands on other people's work. Thank you to everyone listed here.

## The idea

- **[u/leica0000](https://www.reddit.com/user/leica0000)** on Reddit, for the idea that started this project.

## Firmware format and tools

- **[ma1co](https://github.com/ma1co) / [fwtool.py](https://github.com/ma1co/fwtool.py)** (MIT)
  - Reverse-engineered the Sony firmware containers, including the DSLR `cnrjC012` format.
  - Wrote the `cryptXor55` keystream (seed `0x87654321`) that decrypts `DSCA900.APP`.
  - This project uses fwtool as a submodule to unpack the firmware. Our repacker is built on its format code.
  - Without this work, none of this would have been possible.

## Emulation and disassembly

- **[Unicorn Engine](https://www.unicorn-engine.org)** (GPLv2 core, BSD Python bindings): runs the camera's own ARM
  and MIPS code on a Mac. That covers the update checks, the version gate and the language lookup.
- **[Capstone](https://www.capstone-engine.org)** (BSD): disassembles the camera's MIPS and ARM/Thumb code.

## Libraries and utilities

- **[PyCryptodome](https://www.pycryptodome.org)** (BSD / Public Domain): XOR helpers used by fwtool.
- **[PyYAML](https://pyyaml.org)** (MIT): used by fwtool.
- **[libarchive](https://www.libarchive.org) / bsdtar** (BSD): used during the research to unpack Sony's LHa
  self-extracting updater without running it. The build now does this with fwtool's own LZH reader.
- **[Python](https://www.python.org)**.

## Sony

- **Sony Corporation** made the DSLR-A900. Its single worldwide firmware already contains every language this project
  uses. Sony's free *DSLR-A900 Firmware Update Ver.2.00* is the only input.
- Sony's official update instructions (card in the root, format in the camera, MENU + POWER, the version check under
  MENU → DISP):
  - [Sony Asia, Ver.2.00 (Windows)](https://www.sony-asia.com/electronics/support/downloads/Y0014796)
  - [Sony Australia, Ver.2.00 (Mac)](https://sony.com.au/electronics/support/downloads/Y0014797)
  - [Sony UK](https://www.sony.co.uk/electronics/support/downloads/Z0005349)
  - [Sony Japan, how to copy the update file](https://www.sony.jp/ichigan/info2/copy.html)
- Sony and α (Alpha) are trademarks of Sony Group Corporation. This project is not affiliated with or endorsed by Sony.
  No Sony firmware is distributed here.

## AI assistance

- **[Claude Code](https://claude.com/claude-code) (Anthropic):** firmware analysis, emulation, tooling and docs,
  working with the author.
- **Google Gemini:** independently suggested the version-bump approach and summarised the MENU + POWER procedure.
  Both were then checked against the camera's code and Sony's own instructions.
