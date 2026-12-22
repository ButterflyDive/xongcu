# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
# roundtrip_mesh.py - prova que conseguimos reserializar o bloco MESH identico.
# Uso: python roundtrip_mesh.py "arquivo.pet"
import sys, struct
from io import BytesIO
from petlib import pet

def split_blocks(data):
    """Retorna lista de (id, body_bytes) na ordem do arquivo."""
    blocks = []
    s = BytesIO(data)
    while True:
        bid = s.read(4)
        if not bid or len(bid) < 4:
            break
        size, = struct.unpack('<I', s.read(4))
        body = s.read(size)
        blocks.append((bid, body))
    return blocks

def first_diff(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    if len(a) != len(b):
        return n
    return -1

def main(path):
    with open(path, 'rb') as f:
        data = f.read()

    # Sem bloco VERS => versao 1.0 (default). Confere e ajusta o global.
    pet.gVersion = pet.VERSION_1_0
    is_mpet = path.lower().endswith('.mpet')

    blocks = split_blocks(data)
    ok = True
    for bid, body in blocks:
        if bid == b'VERS':
            v = pet.Version(); v.load(BytesIO(body)); pet.gVersion = v
            print("  VERS encontrado -> %r" % v)

    for idx, (bid, body) in enumerate(blocks):
        if bid != b'MESH':
            continue
        mesh = pet.Mesh()
        mesh.load(BytesIO(body), is_mpet)
        out = BytesIO()
        mesh.save(out, is_mpet)
        reser = out.getvalue()
        d = first_diff(body, reser)
        status = "IDENTICO" if d == -1 else ("DIFERE no offset %d" % d)
        print("  MESH[%d]: vertices=%d polygons=%d | original=%d bytes, reserializado=%d bytes -> %s"
              % (idx, len(mesh.vertices), len(mesh.polygons), len(body), len(reser), status))
        if d != -1:
            ok = False
            lo = max(0, d - 8)
            print("    original  : %s" % body[lo:d+8].hex(' '))
            print("    reserializ: %s" % reser[lo:d+8].hex(' '))
    print("RESULTADO:", "TODOS OS MESH IDENTICOS" if ok else "HOUVE DIFERENCA")
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
