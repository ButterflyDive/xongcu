# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
# flip_normals_pet.py - nega as normais de todos os poligonos do MESH de um .pet.
# Util para corrigir um export feito com o sinal de normal errado, SEM reabrir o Blender.
# Uso: python flip_normals_pet.py <in.pet> <out.pet>
import sys, struct
from io import BytesIO
from petlib import pet

def split_blocks(data):
    s = BytesIO(data); out = []
    while True:
        bid = s.read(4)
        if not bid or len(bid) < 4: break
        size, = struct.unpack('<I', s.read(4))
        out.append([bid, s.read(size)])
    return out

def assemble(blocks):
    o = BytesIO()
    for bid, body in blocks:
        o.write(bid); o.write(struct.pack('<I', len(body))); o.write(body)
    return o.getvalue()

def main():
    inp, outp = sys.argv[1], sys.argv[2]
    data = open(inp, 'rb').read()
    is_mpet = inp.lower().endswith('.mpet')
    blocks = split_blocks(data)
    pet.gVersion = pet.VERSION_1_0
    for bid, body in blocks:
        if bid == b'VERS':
            v = pet.Version(); v.load(BytesIO(body)); pet.gVersion = v
    n = 0
    for blk in blocks:
        if blk[0] == b'MESH':
            m = pet.Mesh(); m.load(BytesIO(blk[1]), is_mpet)
            for poly in m.polygons:
                for pi in poly.indices:
                    pi.nx, pi.ny, pi.nz = -pi.nx, -pi.ny, -pi.nz
                    n += 1
            buf = BytesIO(); m.save(buf, is_mpet); blk[1] = buf.getvalue()
    open(outp, 'wb').write(assemble(blocks))
    print("Normais negadas em %d corners -> %s" % (n, outp))

if __name__ == '__main__':
    main()
