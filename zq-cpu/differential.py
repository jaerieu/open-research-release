"""ARM loop arithmetic model vs actual scalar packer/dequantizer. No ARM execution."""
import ctypes as C
import random
import struct
import sys
from pathlib import Path

lib = C.CDLL(str(Path(sys.argv[1]).resolve()))
B = C.c_ubyte * 114
F = C.c_float * 256
for name, args in [('quantize_row_q3_zq_ref', [F, B]), ('dequantize_row_q3_zq', [B, F])]:
    func = getattr(lib, name)
    func.argtypes, func.restype = args + [C.c_int64], None
rng = random.Random(514)
count = 0


def check(block, y):
    global count
    d = struct.unpack_from('<e', block)[0]
    scales = struct.unpack_from('16b', block, 2)
    # SDOT horizontal sums, then signed group scaling; subtract Q8 bsums bias.
    bias = -4 * sum(s * sum(y[g*16:g*16+16]) for g, s in enumerate(scales))
    pos = 0
    mask = 1
    start = 0
    for half in range(2):
        for shift in (0, 2, 4, 6):
            for lane in (0, 16):
                codes = [((block[18+32*half+k] >> shift) & 3) |
                         (4 if block[82+k] & mask else 0) for k in range(lane, lane+16)]
                pos += scales[start//16] * sum(c*v for c, v in zip(codes, y[start:start+16]))
                start += 16
            mask <<= 1
    out = F()
    lib.dequantize_row_q3_zq(block, out, 256)
    ref = sum(w*v for w, v in zip(out, y))
    assert (pos+bias)*d == ref, (count, (pos+bias)*d, ref)
    count += 1


for i in range(260):
    x = F(*([0]*256 if i == 0 else [rng.uniform(-10, 10) for _ in range(256)]))
    b = B()
    lib.quantize_row_q3_zq_ref(x, b, 256)
    if i:
        assert any(b[2:18]) and any(b[:2])
    check(b, rng.choices(range(-128, 128), k=256))
for code in range(8):
    for sc in (-128, -127, 0, 127):
        for y in (-128, 0, 127):
            b = B.from_buffer_copy(struct.pack('<e16b', 1, *([sc]*16)) +
                                   bytes([(code & 3)*85])*64 + bytes([255*(code >> 2)])*32)
            check(b, [y]*256)
for i in range(256):
    b = B.from_buffer_copy(struct.pack('<e16b', 1, *range(-8, 8)) + rng.randbytes(96))
    y = [0]*256
    y[i] = 127
    check(b, y)
print(f'PASS {count} exact single-block comparisons (260 scalar-packed, 96 extremes, 256 one-hot)')
