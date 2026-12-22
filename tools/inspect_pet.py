# free signals: https://194-242-56-10.sslip.io/m/gh
# inspect_pet.py - dump the block structure of a .pet/.mpet file
# Uso: python inspect_pet.py "caminho\arquivo.pet"
import sys, struct
from io import BytesIO

def main(path):
    with open(path, 'rb') as f:
        data = f.read()
    print("Arquivo: %s (%d bytes)" % (path, len(data)))
    stream = BytesIO(data)
    block_no = 0
    while True:
        bid = stream.read(4)
        if not bid or len(bid) < 4:
            break
        size, = struct.unpack('<I', stream.read(4))
        body = stream.read(size)
        block_no += 1
        extra = ""
        # peek count for known countable blocks
        if bid in (b'TEXT', b'SMTL', b'FANM', b'FRAM', b'MOTI', b'COLL', b'EXTR'):
            cnt, = struct.unpack('<I', body[:4])
            extra = "count=%d" % cnt
        elif bid == b'VERS':
            minor, major = body[0], body[1]
            extra = "v%d.%d" % (major, minor)
        elif bid == b'BONE':
            cnt = body[0]
            extra = "bones=%d" % cnt
        print("  [%02d] %-4s size=%-8d %s" % (block_no, bid.decode('latin-1'), size, extra))
    print("Total de blocos: %d" % block_no)

if __name__ == '__main__':
    main(sys.argv[1])
