# pycrc32.py - CRC32 do PangYa para fcrc do updatelist.
# Port de pangbox/pangfiles hash/pycrc32: crc32.MakeTable(0x04C11DB7) (polinomio
# nao-refletido usado no algoritmo refletido do Go) + init/xorout 0xFFFFFFFF.
POLY = 0x04C11DB7

def _make_table(poly):
    t = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = ((c >> 1) ^ poly) if (c & 1) else (c >> 1)
            c &= 0xFFFFFFFF
        t.append(c)
    return t

_TABLE = _make_table(POLY)

def file_checksum(data):
    """Retorna o fcrc unsigned (uint32)."""
    crc = 0xFFFFFFFF
    for b in data:
        crc = _TABLE[(crc ^ b) & 0xFF] ^ (crc >> 8)
        crc &= 0xFFFFFFFF
    return crc ^ 0xFFFFFFFF

def file_checksum_signed(data):
    """Retorna o fcrc como int32 com sinal (como aparece no updatelist)."""
    u = file_checksum(data)
    return u - 2**32 if u >= 2**31 else u
