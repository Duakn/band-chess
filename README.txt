Chess for Xiaomi Smart Band 10 Pro Global 3.201.026 only
======================================================
Native C game compiled into Cortex-M33 hard-float ARM ET_REL, with a Lua
watchface installer. It adds app "Chess" to the application list without
firmware modification. Installation is temporary until the watch reboots.
The installer intentionally does not delete the current watchface or unload
a module. Leave the installer by long-pressing and changing watchface.

Source layout:
  project/chess.c chess.h - original legal move engine and 2-ply CPU
  project/native.c - native LVGL UI, app registration and lifecycle
  project/main.lua - firmware-gated installer (assets placeholder)
  project/gen_assets.py - PNG artwork, 336x480 game preview
  project/pack.py - EasyFace v4 structure builder from header template
  project/test_engine.py - ctypes comparison against python-chess
  project/test_arm.py - ELF relocations, actual ARM code in Unicorn;
                         firmware/LVGL API calls are mocked
  project/test_installer.py - executes Lua with mocked watch interfaces

Build: install arm-none-eabi GCC 14.2 and binutils, adjust CC in build.sh
to its path, run build.sh, gen_assets.py and pack.py. Art rendered using
DejaVu Sans (system font; no font files embedded).
The app platform/bindings come from m0tral/MiWatchNativeApps (MIT license).
The 272-byte file header template is from the open-source MIT Band Face
Pack native_ttt release by Hassan Shakil, source github.com/hassan-xsf/band-face-pack.
Only format metadata is reused, not its game code/assets. See LICENSEs.

Verification: 14,390 random chess positions, explicit special moves and
mate/stalemate, 60 AI plies; exact ARM module emulation through registration,
board UI clicks, AI timer, undo, 2-player mode, mate, destruction; firmware
guard, asset transfer, install flow simulated in Lua; .face roundtrip and
all PNG resources verified. Actual hardware not tested.
