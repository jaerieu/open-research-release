"""Independent 527-word construction on 32 evaluation points. No external seed."""
import collections
from verify import check


def times(x,y):
    """Multiply polynomial coordinates modulo X^5 + X^2 + 1."""
    z=0
    while y:
        if y & 1:
            z ^= x
        x <<= 1
        if x & 32:
            x ^= 37
        y >>= 1
    return z


def build():
    """Use all Boolean functionals x -> a.x + b.(x^3) + c, then translate by e0."""
    cubes = [times(x,times(x,x)) for x in range(32)]
    linear = {sum((((x&a).bit_count()+(cubes[x]&b).bit_count()+c)&1) << x
                  for x in range(32)) for a in range(32) for b in range(32) for c in range(2)}
    assert len(linear)==2048 and min(x.bit_count() for x in linear if x)==12
    return sorted(x ^ 1 for x in linear if (x ^ 1).bit_count()==15)


def serialize(words):
    return ''.join(f'{w:08X}\n' for w in words).encode('ascii')


if __name__=='__main__':
    import sys
    data=serialize(build())
    check(data,count=527)
    sys.stdout.buffer.write(data)
