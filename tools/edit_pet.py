# edit_pet.py - edicao cirurgica de arquivos PangYa .pet/.mpet
#
# Mantem TODOS os blocos byte-a-byte identicos ao original e reescreve apenas
# o bloco MESH modificado. Maxima compatibilidade com o jogo.
#
# Comandos:
#   python edit_pet.py roundtrip   in.pet  out.pet
#       -> regrava sem mudar nada; confirma que a saida == entrada (teste de seguranca)
#
#   python edit_pet.py delete-tex  in.pet  out.pet  IDX[,IDX,...]
#       -> apaga todos os poligonos que usam a(s) textura(s) indicada(s),
#          remove os vertices que ficaram sem uso e reindexa.
#
import sys, struct
from io import BytesIO
from petlib import pet


def split_blocks(data):
    blocks = []
    s = BytesIO(data)
    while True:
        bid = s.read(4)
        if not bid or len(bid) < 4:
            break
        size, = struct.unpack('<I', s.read(4))
        body = s.read(size)
        blocks.append([bid, body])
    return blocks


def assemble(blocks):
    out = BytesIO()
    for bid, body in blocks:
        out.write(bid)
        out.write(struct.pack('<I', len(body)))
        out.write(body)
    return out.getvalue()


def detect_version(blocks):
    for bid, body in blocks:
        if bid == b'VERS':
            v = pet.Version()
            v.load(BytesIO(body))
            return v
    return pet.VERSION_1_0


def parse_mesh(body, is_mpet):
    m = pet.Mesh()
    m.load(BytesIO(body), is_mpet)
    return m


def read_texture_names(blocks):
    """Le os nomes das texturas do bloco TEXT (na ordem = indice de textura)."""
    for bid, body in blocks:
        if bid == b'TEXT':
            s = BytesIO(body)
            count, = struct.unpack('<I', s.read(4))
            names = []
            for _ in range(count):
                fn = s.read(32).split(b'\x00')[0].decode('latin-1', 'replace')
                s.read(12)  # flag(1)+group(1)+pad(2)+diffuse(4)+handle(4)
                names.append(fn)
            return names
    return []


def resolve_targets(tokens, names):
    """Cada token pode ser um numero (indice) ou parte de um nome de textura."""
    targets = set()
    for tok in tokens:
        tok = tok.strip()
        if not tok:
            continue
        if tok.isdigit():
            targets.add(int(tok))
        else:
            matched = [i for i, n in enumerate(names) if tok.lower() in n.lower()]
            if not matched:
                raise SystemExit("ERRO: nenhuma textura combina com '%s'. Use 'list' para ver os nomes." % tok)
            targets.update(matched)
    return targets


def serialize_mesh(mesh, is_mpet):
    out = BytesIO()
    mesh.save(out, is_mpet)
    return out.getvalue()


def delete_textures(mesh, targets):
    """Remove poligonos cujas texturas estao em `targets`, poda vertices orfaos."""
    if mesh.mpetexs:
        raise SystemExit("ERRO: malha .mpet com mpetex nao e suportada por delete-tex "
                         "(quebraria os indices de extra-values).")

    keep = [i for i in range(len(mesh.polygons)) if mesh.texmap[i] not in targets]
    removed = len(mesh.polygons) - len(keep)

    used = set()
    for i in keep:
        for pidx in mesh.polygons[i].indices:
            used.add(pidx.index)

    old_sorted = sorted(used)
    remap = {old: new for new, old in enumerate(old_sorted)}

    new_vertices = [mesh.vertices[o] for o in old_sorted]
    new_polys, new_texmap, new_mapv12 = [], [], []
    for i in keep:
        poly = mesh.polygons[i]
        for pidx in poly.indices:
            pidx.index = remap[pidx.index]
        new_polys.append(poly)
        new_texmap.append(mesh.texmap[i])
        if mesh.map_v12:
            new_mapv12.append(mesh.map_v12[i])

    removed_verts = len(mesh.vertices) - len(new_vertices)
    mesh.vertices = new_vertices
    mesh.polygons = new_polys
    mesh.texmap = new_texmap
    mesh.map_v12 = new_mapv12
    return removed, removed_verts


def flatten_textures(mesh, targets, target_y=None):
    """Achata (preenche) a regiao das texturas-alvo movendo SO os vertices
    EXCLUSIVOS dessas texturas para `target_y`. Os vertices de borda
    (compartilhados com outras texturas) ficam intactos -> nao rasga a malha.
    NAO remove poligonos/vertices/texturas -> nenhum grupo fica vazio, nenhum
    indice muda -> seguro contra o crash de grupo vazio (FANM/batch)."""
    if mesh.mpetexs:
        raise SystemExit("ERRO: malha .mpet nao suportada por flatten-tex.")

    tgt_v, other_v = set(), set()
    for i, poly in enumerate(mesh.polygons):
        is_tgt = mesh.texmap[i] in targets
        for pidx in poly.indices:
            (tgt_v if is_tgt else other_v).add(pidx.index)

    shared = tgt_v & other_v          # borda (margem)
    exclusive = tgt_v - other_v       # interior/fundo a mover

    if target_y is None:
        ref = shared if shared else tgt_v
        target_y = sum(mesh.vertices[v].y for v in ref) / len(ref)

    for v in exclusive:
        mesh.vertices[v].y = target_y

    return len(exclusive), len(shared), target_y


def cmd_flatten_tex(inp, outp, idx_str, target_y=None):
    with open(inp, 'rb') as f:
        data = f.read()
    is_mpet = inp.lower().endswith('.mpet')
    blocks = split_blocks(data)
    pet.gVersion = detect_version(blocks)

    names = read_texture_names(blocks)
    targets = resolve_targets(idx_str.split(','), names)
    print("  alvos: %s" % ", ".join("[%d]%s" % (i, names[i] if i < len(names) else "?") for i in sorted(targets)))

    found = False
    for blk in blocks:
        if blk[0] == b'MESH':
            mesh = parse_mesh(blk[1], is_mpet)
            moved, kept, ty = flatten_textures(mesh, targets, target_y)
            blk[1] = serialize_mesh(mesh, is_mpet)
            print("  MESH: movidos %d vertices interiores para Y=%.2f (margem %d vertices intacta)"
                  % (moved, ty, kept))
            found = True
    if not found:
        raise SystemExit("ERRO: nenhum bloco MESH encontrado.")

    out = assemble(blocks)
    with open(outp, 'wb') as f:
        f.write(out)
    print("Salvo: %s (%d bytes, original %d bytes -- mesmo tamanho esperado)" % (outp, len(out), len(data)))
    return 0


def cmd_roundtrip(inp, outp):
    with open(inp, 'rb') as f:
        data = f.read()
    is_mpet = inp.lower().endswith('.mpet')
    blocks = split_blocks(data)
    pet.gVersion = detect_version(blocks)

    for blk in blocks:
        if blk[0] == b'MESH':
            mesh = parse_mesh(blk[1], is_mpet)
            blk[1] = serialize_mesh(mesh, is_mpet)

    out = assemble(blocks)
    with open(outp, 'wb') as f:
        f.write(out)

    identical = (out == data)
    print("roundtrip: entrada=%d bytes, saida=%d bytes -> %s"
          % (len(data), len(out), "IDENTICO" if identical else "DIFERENTE!"))
    if not identical:
        n = min(len(out), len(data))
        for i in range(n):
            if out[i] != data[i]:
                print("  primeira diferenca no offset %d" % i)
                break
    return 0 if identical else 1


def cmd_list(inp):
    with open(inp, 'rb') as f:
        data = f.read()
    blocks = split_blocks(data)
    names = read_texture_names(blocks)
    print("Texturas em %s:" % inp)
    for i, n in enumerate(names):
        print("  [%2d] %s" % (i, n))
    return 0


def cmd_delete_tex(inp, outp, idx_str):
    with open(inp, 'rb') as f:
        data = f.read()
    is_mpet = inp.lower().endswith('.mpet')
    blocks = split_blocks(data)
    pet.gVersion = detect_version(blocks)

    names = read_texture_names(blocks)
    targets = resolve_targets(idx_str.split(','), names)
    print("  alvos: %s" % ", ".join("[%d]%s" % (i, names[i] if i < len(names) else "?") for i in sorted(targets)))

    found = False
    for blk in blocks:
        if blk[0] == b'MESH':
            mesh = parse_mesh(blk[1], is_mpet)
            rp, rv = delete_textures(mesh, targets)
            blk[1] = serialize_mesh(mesh, is_mpet)
            print("  MESH: removidos %d poligonos e %d vertices"
                  % (rp, rv))
            found = True

    if not found:
        raise SystemExit("ERRO: nenhum bloco MESH encontrado.")

    out = assemble(blocks)
    with open(outp, 'wb') as f:
        f.write(out)
    print("Salvo: %s (%d bytes, original %d bytes)" % (outp, len(out), len(data)))
    return 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == 'list' and len(argv) == 3:
        return cmd_list(argv[2])
    if cmd == 'roundtrip' and len(argv) == 4:
        return cmd_roundtrip(argv[2], argv[3])
    if cmd == 'delete-tex' and len(argv) == 5:
        return cmd_delete_tex(argv[2], argv[3], argv[4])
    if cmd == 'flatten-tex' and len(argv) in (5, 6):
        ty = float(argv[5]) if len(argv) == 6 else None
        return cmd_flatten_tex(argv[2], argv[3], argv[4], ty)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
