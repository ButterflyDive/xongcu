# free signals: https://194-242-56-10.sslip.io/m/gh
# info_pet.py - carrega o Puppet inteiro e mostra texturas + polígonos por textura
# Uso: python info_pet.py "arquivo.pet"
import sys
from collections import Counter
from petlib import pet

def main(path):
    pup = pet.Puppet()
    with open(path, 'rb') as f:
        pup.load(f)

    print("Versao:", pup.version if pup.version else "1.0 (sem bloco VERS)")
    print("Bones :", len(pup.bones))
    print("Texturas (%d):" % len(pup.textures))
    for i, t in enumerate(pup.textures):
        print("  [%2d] %s" % (i, t.fn.decode('latin-1', 'replace')))

    for mi, mesh in enumerate(pup.meshes):
        hist = Counter(mesh.texmap)
        print("\nMESH[%d]: %d vertices, %d poligonos" % (mi, len(mesh.vertices), len(mesh.polygons)))
        print("  poligonos por indice de textura:")
        for tex_idx in sorted(hist):
            name = pup.textures[tex_idx].fn.decode('latin-1','replace') if tex_idx < len(pup.textures) else "?"
            print("    textura[%2d] %-24s -> %d poligonos" % (tex_idx, name, hist[tex_idx]))

if __name__ == '__main__':
    main(sys.argv[1])
