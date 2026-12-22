# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
# snap_to_reference.py - "encaixa" um .pet exportado pelo Blender de volta nos
# valores EXATOS do .pet original onde a geometria nao foi editada, eliminando o
# ruido de precisao float do round-trip (que causa Z-fighting / triangulos
# escuros nas faces de decalque). So o que voce REALMENTE mexeu fica diferente.
#
# Uso: python snap_to_reference.py <export.pet> <referencia.pet> <out.pet>
#                                   [vtol=0.05] [ntol=0.02] [utol=0.001]
#
# - vertice: se |export - ref| < vtol  -> usa a posicao exata do ref
# - normal : por corner, se < ntol     -> usa a normal exata do ref
# - uv     : por corner, se < utol     -> usa o uv exato do ref
# Requer mesma contagem/ordem de vertices e poligonos (vale p/ round-trip e p/
# edicoes que so MOVEM vertices). Se diferir, avisa e encaixa so o que casar.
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

def load_blocks_mesh(path):
    data = open(path, 'rb').read()
    blocks = split_blocks(data)
    ver = pet.VERSION_1_0
    for bid, body in blocks:
        if bid == b'VERS':
            v = pet.Version(); v.load(BytesIO(body)); ver = v
    return data, blocks, ver

def parse_mesh(blocks, is_mpet):
    for bid, body in blocks:
        if bid == b'MESH':
            m = pet.Mesh(); m.load(BytesIO(body), is_mpet)
            return m
    return None

def main():
    exp_path, ref_path, out_path = sys.argv[1:4]
    vtol = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
    ntol = float(sys.argv[5]) if len(sys.argv) > 5 else 0.02
    utol = float(sys.argv[6]) if len(sys.argv) > 6 else 0.001

    is_mpet = exp_path.lower().endswith('.mpet')
    exp_data, exp_blocks, exp_ver = load_blocks_mesh(exp_path)
    ref_data, ref_blocks, ref_ver = load_blocks_mesh(ref_path)
    pet.gVersion = exp_ver

    me = parse_mesh(exp_blocks, is_mpet)
    mr = parse_mesh(ref_blocks, is_mpet)

    snapped_v = snapped_n = snapped_u = 0

    # vertices
    nv = min(len(me.vertices), len(mr.vertices))
    if len(me.vertices) != len(mr.vertices):
        print("AVISO: contagem de vertices diferente (%d vs %d) - encaixando so os %d primeiros"
              % (len(me.vertices), len(mr.vertices), nv))
    for i in range(nv):
        ve, vr = me.vertices[i], mr.vertices[i]
        if abs(ve.x-vr.x) < vtol and abs(ve.y-vr.y) < vtol and abs(ve.z-vr.z) < vtol:
            ve.x, ve.y, ve.z = vr.x, vr.y, vr.z
            snapped_v += 1

    # poligonos (corner a corner; ordem/winding ja batem no round-trip)
    npg = min(len(me.polygons), len(mr.polygons))
    if len(me.polygons) != len(mr.polygons):
        print("AVISO: contagem de poligonos diferente (%d vs %d) - encaixando so os %d primeiros"
              % (len(me.polygons), len(mr.polygons), npg))
    reordered = 0
    for i in range(npg):
        pe, pr = me.polygons[i], mr.polygons[i]
        # casa os corners pelo INDICE DE VERTICE (robusto a rotacao de corner)
        ref_by_idx = {cr.index: cr for cr in pr.indices}
        for ce in pe.indices:
            cr = ref_by_idx.get(ce.index)
            if cr is None:
                continue
            if abs(ce.nx-cr.nx) < ntol and abs(ce.ny-cr.ny) < ntol and abs(ce.nz-cr.nz) < ntol:
                ce.nx, ce.ny, ce.nz = cr.nx, cr.ny, cr.nz
                snapped_n += 1
            ue, ur = ce.uvMapping[0], cr.uvMapping[0]
            if abs(ue.u-ur.u) < utol and abs(ue.v-ur.v) < utol:
                ue.u, ue.v = ur.u, ur.v
                snapped_u += 1
        # restaura a ORDEM exata dos corners igual ao original (face nao editada)
        eset = set(c.index for c in pe.indices)
        if eset == set(cr.index for cr in pr.indices) and len(eset) == 3:
            by_idx = {c.index: c for c in pe.indices}
            new_order = [by_idx[cr.index] for cr in pr.indices]
            if [c.index for c in new_order] != [c.index for c in pe.indices]:
                reordered += 1
            pe.indices = new_order
    print("corners reordenados p/ casar com o original: %d/%d faces" % (reordered, npg))

    # re-serializa so o MESH do export
    for blk in exp_blocks:
        if blk[0] == b'MESH':
            buf = BytesIO(); me.save(buf, is_mpet); blk[1] = buf.getvalue()

    open(out_path, 'wb').write(assemble(exp_blocks))
    print("encaixados: %d/%d vertices, %d normais, %d uvs -> %s"
          % (snapped_v, nv, snapped_n, snapped_u, out_path))

if __name__ == '__main__':
    main()
