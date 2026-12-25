#!/bin/sh
set -eu
src="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
gcc -std=gnu11 -O3 -mavx2 -mfma -fopenmp "$src/zq_tmac_q3.c" "$src/test_zqt3_io.c" -lm -o check
./check
