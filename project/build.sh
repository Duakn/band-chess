#!/bin/sh
set -eu
cd "$(dirname "$0")"
P=../MiWatchNativeApps
CC=${CC:-arm-none-eabi-gcc}
FLAGS="-mcpu=cortex-m33 -mthumb -mfloat-abi=hard -mfpu=fpv5-sp-d16 -ffreestanding -fno-common -fno-builtin -nostdlib -fno-jump-tables -fno-optimize-sibling-calls -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -fdata-sections -ffunction-sections -Os -I$P -DMB10P_FW_VERSION=3201026 -Wall -Wextra -Werror"
mkdir -p build
for f in chess native runtime; do "$CC" $FLAGS -c "$f.c" -o "build/$f.o"; done
"$CC" -mcpu=cortex-m33 -mthumb -mfloat-abi=hard -mfpu=fpv5-sp-d16 -nostdlib -r -T "$P/mb10pro/mb10pro.ld" -o build/chess.elf build/chess.o build/native.o build/runtime.o
${NM:-arm-none-eabi-nm} -u build/chess.elf
