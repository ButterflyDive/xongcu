# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
# deep_compare.py - casa os triangulos do .pet original com os do exportado pelo
# conjunto de indices de vertice e compara FACE A FACE: winding (sentido),
# texmap (textura), UV e normal por vertice. Acha o que o validador por-multiset
# nao pega.
# Uso: python deep_compare.py <original.pet> <export.pet>
import sys
from collections import defaultdict
from petlib import pet


def load_mesh(path):
    m = pet.Puppet()
    with open(path, 'rb') as f:
        m.load(f)
    return m.meshes[0]


def parity(t):
    """0 = permutacao par (mesmo sentido do sorted), 1 = impar (sentido invertido)."""
    idx = list(t)
    inv = 0
    for i in range(3):
        for j in range(i + 1, 3):
            if idx[i] > idx[j]:
                inv += 1
    return inv % 2


def face_map(mesh):
    fm = defaultdict(list)
    for pi, poly in enumerate(mesh.polygons):
        idxs = tuple(poly.indices[k].index for k in range(3))
        key = frozenset(idxs)
        fm[key].append((pi, idxs))
    return fm


def main():
    a = load_mesh(sys.argv[1])
    b = load_mesh(sys.argv[2])
    fa, fb = face_map(a), face_map(b)

    matched = 0
    wind_diff = tex_diff = uv_diff = nrm_diff = 0
    unmatched = 0
    examples_wind = []
    examples_tex = []

    for key, alist in fa.items():
        blist = fb.get(key)
        if not blist or len(blist) != len(alist):
            unmatched += len(alist)
            continue
        # casa por ordem (degenerados/duplicados raros)
        for (api, aidx), (bpi, bidx) in zip(alist, blist):
            matched += 1
            # winding
            if parity(aidx) != parity(bidx):
                wind_diff += 1
                if len(examples_wind) < 5:
                    examples_wind.append((aidx, bidx))
            # texmap
            if a.texmap[api] != b.texmap[bpi]:
                tex_diff += 1
                if len(examples_tex) < 5:
                    examples_tex.append((a.texmap[api], b.texmap[bpi], aidx))
            # uv/normal por vertice (casa pelo indice de vertice)
            auv = {pi.index: (round(pi.uvMapping[0].u, 4), round(pi.uvMapping[0].v, 4)) for pi in a.polygons[api].indices}
            buv = {pi.index: (round(pi.uvMapping[0].u, 4), round(pi.uvMapping[0].v, 4)) for pi in b.polygons[bpi].indices}
            if auv != buv:
                uv_diff += 1
            anr = {pi.index: (round(pi.nx, 2), round(pi.ny, 2), round(pi.nz, 2)) for pi in a.polygons[api].indices}
            bnr = {pi.index: (round(pi.nx, 2), round(pi.ny, 2), round(pi.nz, 2)) for pi in b.polygons[bpi].indices}
            if anr != bnr:
                nrm_diff += 1

    print("faces casadas      : %d" % matched)
    print("faces nao casadas  : %d" % unmatched)
    print("WINDING diferente  : %d  %s" % (wind_diff, "<<< provavel causa visual" if wind_diff else ""))
    print("TEXMAP diferente   : %d  %s" % (tex_diff, "<<< textura por face errada" if tex_diff else ""))
    print("UV diferente       : %d" % uv_diff)
    print("NORMAL diferente   : %d" % nrm_diff)
    if examples_wind:
        print("\nex winding (orig -> export):")
        for ai, bi in examples_wind:
            print("  %s  ->  %s" % (ai, bi))
    if examples_tex:
        print("\nex texmap (orig_tex -> export_tex, face):")
        for at, bt, ai in examples_tex:
            print("  %d -> %d   face=%s" % (at, bt, ai))


if __name__ == '__main__':
    main()
