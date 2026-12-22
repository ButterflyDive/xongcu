# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
# validate_export.py - compara o MESH de um .pet exportado pelo Blender com o
# .pet original, para validar os transforms do exportador SEM precisar do jogo.
#
# Uso: python validate_export.py <original.pet> <exportado.pet>
#
# Faz comparacoes independentes de ordem (multiset), porque a triangulacao do
# Blender pode reordenar os poligonos:
#   - contagem de vertices / poligonos
#   - posicoes dos vertices (indice a indice, com tolerancia)  -> valida eixos
#   - topologia: multiset dos triangulos (conjuntos de 3 indices)
#   - texmap: contagem por textura                              -> valida material
#   - UV por corner (vidx,u,v)                                  -> valida flip de V
#   - normais por corner (vidx,nx,ny,nz)                        -> valida sinal/winding
import sys
from io import BytesIO
from collections import Counter
from petlib import pet


def load_mesh(path):
    m = pet.Puppet()
    with open(path, 'rb') as f:
        m.load(f)
    return m.meshes[0]


def vpos(mesh):
    return [(round(v.x, 3), round(v.y, 3), round(v.z, 3)) for v in mesh.vertices]


def tris(mesh):
    return Counter(tuple(sorted(p.indices[k].index for k in range(3))) for p in mesh.polygons)


def corners_uv(mesh):
    c = Counter()
    for p in mesh.polygons:
        for pi in p.indices:
            uv = pi.uvMapping[0]
            c[(pi.index, round(uv.u, 4), round(uv.v, 4))] += 1
    return c


def corners_nrm(mesh, neg=False):
    c = Counter()
    for p in mesh.polygons:
        for pi in p.indices:
            nx, ny, nz = pi.nx, pi.ny, pi.nz
            if neg:
                nx, ny, nz = -nx, -ny, -nz
            c[(pi.index, round(nx, 2), round(ny, 2), round(nz, 2))] += 1
    return c


def main():
    a = load_mesh(sys.argv[1])
    b = load_mesh(sys.argv[2])
    print("== ORIGINAL %s ==" % sys.argv[1])
    print("== EXPORTADO %s ==" % sys.argv[2])
    print()

    ok = True

    # contagens
    print("vertices : orig=%d  export=%d  %s" % (len(a.vertices), len(b.vertices),
          "OK" if len(a.vertices) == len(b.vertices) else "DIFERENTE"))
    print("poligonos: orig=%d  export=%d  %s" % (len(a.polygons), len(b.polygons),
          "OK" if len(a.polygons) == len(b.polygons) else "DIFERENTE"))
    ok &= len(a.vertices) == len(b.vertices) and len(a.polygons) == len(b.polygons)

    # posicoes (indice a indice)
    if len(a.vertices) == len(b.vertices):
        pa, pb = vpos(a), vpos(b)
        maxd = 0.0
        for (xa, ya, za), (xb, yb, zb) in zip(pa, pb):
            maxd = max(maxd, abs(xa - xb), abs(ya - yb), abs(za - zb))
        good = maxd < 0.01
        print("posicoes : desvio max = %.4f  %s" % (maxd, "OK" if good else "RUIM (eixos/transform errados)"))
        ok &= good

    # topologia
    ta, tb = tris(a), tris(b)
    print("topologia: triangulos identicos? %s" % ("OK" if ta == tb else "DIFERENTE (%d vs %d unicos)" % (len(ta), len(tb))))
    ok &= (ta == tb)

    # texmap
    ca, cb = Counter(a.texmap), Counter(b.texmap)
    print("texmap   : %s%s" % ("OK" if ca == cb else "DIFERENTE", "" if ca == cb else "  orig=%s export=%s" % (dict(ca), dict(cb))))
    ok &= (ca == cb)

    # UV
    ua, ub = corners_uv(a), corners_uv(b)
    print("UV       : corners batem? %s" % ("OK" if ua == ub else "DIFERENTE (%d em comum de %d)" % (len(ua & ub), len(ua))))

    # normais (testa os dois sinais)
    na = corners_nrm(a)
    nb_pos = corners_nrm(b, neg=False)
    nb_neg = corners_nrm(b, neg=True)
    if na == nb_pos:
        print("normais  : OK (mesmo sinal -> exportar com negate_normals=False)")
    elif na == nb_neg:
        print("normais  : INVERTIDAS -> exportar com negate_normals=True")
    else:
        print("normais  : nao batem nem invertidas (em comum: +%d / -%d de %d)"
              % (len(na & nb_pos), len(na & nb_neg), len(na)))

    print()
    print("RESULTADO:", "ROUND-TRIP FIEL (geometria) " if ok else "PRECISA AJUSTE")


if __name__ == '__main__':
    main()
