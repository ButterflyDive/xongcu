# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import (absolute_import, division, print_function, unicode_literals)

# export_mpet.py - exportador PangYa .pet (mapas) para o addon pet-source_tools.
#
# Estrategia "preserva-estrutura": le o .pet ORIGINAL de referencia, mantem todos
# os blocos (TEXT/BONE/FANM/FRAM/MOTI/COLL...) byte-a-byte e reescreve SOMENTE o
# bloco MESH com a geometria editada no Blender. Maxima compatibilidade e o menor
# risco possivel de crash no jogo.
#
# Suporta o caso de MAPA: 1 osso root com matriz identidade, peso (id=0, weight=255).
# (Personagens com skinning multi-osso NAO sao alvo deste exportador.)
#
# Inverte exatamente o que o import_mpet faz:
#   - import: world = matrix @ vertpos   ->   export: vertpos = matrix^-1 @ world
#   - import: uv = (u, 1-v)              ->   export: u = uv.x ; v = 1 - uv.y
#   - import: flip_normals() no fim      ->   export: inverte o winding de volta
#
# A serializacao do MESH e feita aqui (inline) e NAO usa o pet.py do addon
# (que tem bugs conhecidos de escrita).

import os
import struct
import time

import bpy
from mathutils import Matrix
from bpy_extras.io_utils import axis_conversion

from .pet import Puppet

# Tolerancias do "snap" contra o .pet original (encaixa de volta o que NAO foi
# editado, matando o ruido de precisao float e restaurando a ordem dos corners
# - o engine do PangYa e sensivel a ordem dos vertices dentro do triangulo).
SNAP_VTOL = 0.05   # posicao do vertice
SNAP_NTOL = 0.05   # normal por corner
SNAP_UTOL = 0.005  # uv por corner


# ---------------------------------------------------------------------------
# Blocos do container .pet (id de 4 bytes + u32 tamanho + corpo)
# ---------------------------------------------------------------------------
def split_blocks(data):
    blocks = []
    i = 0
    while i + 8 <= len(data):
        bid = data[i:i + 4]
        size = struct.unpack_from('<I', data, i + 4)[0]
        body = data[i + 8:i + 8 + size]
        blocks.append([bid, body])
        i += 8 + size
    return blocks


def assemble(blocks):
    out = bytearray()
    for bid, body in blocks:
        out += bid
        out += struct.pack('<I', len(body))
        out += body
    return bytes(out)


def detect_version_ge_12(blocks):
    """Retorna True se o .pet e versao >= 1.2 (PolygonIndex/Mesh tem campos extras)."""
    for bid, body in blocks:
        if bid == b'VERS' and len(body) >= 2:
            major, minor = body[0], body[1]
            return (major, minor) >= (1, 2)
    return False


def fanm_material_names(blocks):
    """Le os material_name das entradas FANM (1:1 com as texturas)."""
    for bid, body in blocks:
        if bid == b'FANM':
            names = []
            count = struct.unpack_from('<I', body, 0)[0]
            off = 4
            for _ in range(count):
                # group(1) + name(32) + material_name(32)
                mat = body[off + 1 + 32: off + 1 + 32 + 32].split(b'\x00')[0]
                names.append(mat.decode('latin-1', 'replace'))
                off += 65
            return names
    return []


# ---------------------------------------------------------------------------
# Serializacao do MESH (v1.0/1.1: nao-mpet, sem map_v12; v1.2+: com count/map_v12)
# ---------------------------------------------------------------------------
def build_mesh_block(vertices, polygons, texmap, ge_12):
    """vertices: lista de (x,y,z)
       polygons: lista de 3-tuplas de (vidx, nx,ny,nz, u,v)
       texmap:   lista (1 byte por poligono) com o indice de textura"""
    b = bytearray()
    b += struct.pack('<I', len(vertices))
    for (x, y, z) in vertices:
        b += struct.pack('<3f', x, y, z)
        # bone weight unico: weight=255, id=0  (mapa, osso root)
        b += struct.pack('<BB', 255, 0)
        # Vertex.save: se < 2 bone weights, escreve 2 bytes de padding
        b += b'\x00\x00'

    b += struct.pack('<I', len(polygons))
    for tri in polygons:
        for (vidx, nx, ny, nz, u, v) in tri:
            b += struct.pack('<I', vidx)
            b += struct.pack('<3f', nx, ny, nz)
            if ge_12:
                b += struct.pack('<B', 1)        # 1 UV
            b += struct.pack('<2f', u, v)

    for t in texmap:
        b += struct.pack('<B', t & 0xFF)

    if ge_12:
        # map_v12: 1 byte por poligono (preservar 0 se nao soubermos -> seguro p/ mapas v1.0/1.1)
        for _ in polygons:
            b += struct.pack('<B', 0)
    return bytes(b)


# ---------------------------------------------------------------------------
# Coleta da geometria do objeto Blender -> espaco .pet
# ---------------------------------------------------------------------------
def import_matrix():
    """Mesma matriz de conversao de eixos usada no import_mpet/__init__."""
    m = axis_conversion(from_forward='Z', from_up='Y', to_forward='-X', to_up='Z').to_4x4()
    m = m @ Matrix.Scale(-1, 4, (1, 0, 0)).to_4x4()
    return m


def collect_geometry(obj, reverse_winding=True, negate_normals=False):
    mesh = obj.data
    mesh.calc_loop_triangles()
    try:
        mesh.calc_normals_split()
    except Exception:
        pass

    minv = import_matrix().inverted()
    mw = obj.matrix_world

    # Vertices (posicoes) no espaco .pet
    vertices = []
    for v in mesh.vertices:
        co = minv @ (mw @ v.co)
        vertices.append((co.x, co.y, co.z))

    uv_layer = mesh.uv_layers.active.data if mesh.uv_layers.active else None

    polygons = []
    texmap = []
    for lt in mesh.loop_triangles:
        corners = []
        order = (2, 1, 0) if reverse_winding else (0, 1, 2)
        for k in order:
            loop_i = lt.loops[k]
            vidx = lt.vertices[k]
            n = mesh.loops[loop_i].normal
            nx, ny, nz = (-n.x, -n.y, -n.z) if negate_normals else (n.x, n.y, n.z)
            if uv_layer:
                uv = uv_layer[loop_i].uv
                u, vv = uv.x, 1.0 - uv.y
            else:
                u, vv = 0.0, 0.0
            corners.append((vidx, nx, ny, nz, u, vv))
        polygons.append(tuple(corners))
        texmap.append(lt.material_index)

    return vertices, polygons, texmap


# ---------------------------------------------------------------------------
# Descoberta do .pet de referencia (setado pelo importador em collection/obj)
# ---------------------------------------------------------------------------
def find_reference_pet(obj, fallback):
    for holder in (obj,) + tuple(obj.users_collection):
        src = holder.get('source_pet')
        if src and os.path.exists(src):
            return src
    if fallback and os.path.exists(fallback):
        return fallback
    return None


def snap_to_reference(vertices, polygons, ref_path, report):
    """Encaixa posicoes/normais/UVs de volta nos valores EXATOS do .pet original
    onde a geometria nao foi editada, e RESTAURA a ordem dos corners igual ao
    original (o engine do PangYa depende disso). So o que voce editou fica
    diferente. Requer mesma contagem/ordem de vertices e poligonos (vale p/
    edicoes que so MOVEM vertices)."""
    ref = Puppet()
    with open(ref_path, 'rb') as f:
        ref.load(f)
    if not ref.meshes:
        return vertices, polygons
    rm = ref.meshes[0]

    if len(vertices) != len(rm.vertices) or len(polygons) != len(rm.polygons):
        report('WARNING', "Geometria mudou de contagem (verts %d/%d, polys %d/%d): "
               "sem snap contra o original. Faces novas podem precisar de ajuste."
               % (len(vertices), len(rm.vertices), len(polygons), len(rm.polygons)))
        return vertices, polygons

    sv = sn = su = ro = 0
    for i, (x, y, z) in enumerate(vertices):
        rv = rm.vertices[i]
        if abs(x - rv.x) < SNAP_VTOL and abs(y - rv.y) < SNAP_VTOL and abs(z - rv.z) < SNAP_VTOL:
            vertices[i] = (rv.x, rv.y, rv.z)
            sv += 1

    new_polys = []
    for i, tri in enumerate(polygons):
        rpoly = rm.polygons[i]
        ref_by_idx = {pi.index: pi for pi in rpoly.indices}
        corners = []
        for (vidx, nx, ny, nz, u, v) in tri:
            rc = ref_by_idx.get(vidx)
            if rc is not None:
                if abs(nx - rc.nx) < SNAP_NTOL and abs(ny - rc.ny) < SNAP_NTOL and abs(nz - rc.nz) < SNAP_NTOL:
                    nx, ny, nz = rc.nx, rc.ny, rc.nz
                    sn += 1
                ru, rv2 = rc.uvMapping[0].u, rc.uvMapping[0].v
                if abs(u - ru) < SNAP_UTOL and abs(v - rv2) < SNAP_UTOL:
                    u, v = ru, rv2
                    su += 1
            corners.append((vidx, nx, ny, nz, u, v))
        eset = {c[0] for c in corners}
        if len(eset) == 3 and eset == {pi.index for pi in rpoly.indices}:
            by_idx = {c[0]: c for c in corners}
            new_order = [by_idx[pi.index] for pi in rpoly.indices]
            if [c[0] for c in new_order] != [c[0] for c in corners]:
                ro += 1
            corners = new_order
        new_polys.append(tuple(corners))

    report('INFO', "snap vs original: %d verts, %d normais, %d uvs encaixados, %d faces reordenadas"
           % (sv, sn, su, ro))
    return vertices, new_polys


def export_object(obj, out_path, ref_path, report):
    with open(ref_path, 'rb') as f:
        ref = f.read()
    blocks = split_blocks(ref)
    ge_12 = detect_version_ge_12(blocks)

    vertices, polygons, texmap = collect_geometry(obj, negate_normals=True)
    vertices = list(vertices)
    vertices, polygons = snap_to_reference(vertices, polygons, ref_path, report)

    # Aviso: nenhuma textura com entrada FANM pode ficar sem poligonos (trava de crash)
    fanm = fanm_material_names(blocks)
    used = set(texmap)
    n_tex = 0
    for bid, body in blocks:
        if bid == b'TEXT':
            n_tex = struct.unpack_from('<I', body, 0)[0]
    empty_with_fanm = [i for i in range(min(n_tex, len(fanm)))
                       if i not in used and fanm[i]]
    if empty_with_fanm:
        report('WARNING', "Texturas com FANM e SEM poligonos (risco de crash): %s"
               % ", ".join("[%d]%s" % (i, fanm[i]) for i in empty_with_fanm))

    mesh_body = build_mesh_block(vertices, polygons, texmap, ge_12)

    replaced = False
    for blk in blocks:
        if blk[0] == b'MESH':
            blk[1] = mesh_body
            replaced = True
            break
    if not replaced:
        report('ERROR', "Bloco MESH nao encontrado no .pet de referencia.")
        return False

    out_dir = os.path.dirname(out_path)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    with open(out_path, 'wb') as f:
        f.write(assemble(blocks))

    report('INFO', "Exportado %s: %d vertices, %d poligonos (ref: %s)"
           % (os.path.basename(out_path), len(vertices), len(polygons), os.path.basename(ref_path)))
    return True


def save(operator, context):
    t0 = time.process_time()
    obj = context.active_object
    if obj is None or obj.type != 'MESH':
        operator.report({'ERROR'}, "Selecione um objeto de MALHA (o mapa) para exportar.")
        return {'CANCELLED'}

    out_path = operator.filepath
    ref = find_reference_pet(obj, getattr(operator, 'reference_pet', None))
    if ref is None:
        operator.report({'ERROR'},
                        "Nao achei o .pet original de referencia. Reimporte o mapa "
                        "(o importador grava o caminho) ou exporte por cima do arquivo original.")
        return {'CANCELLED'}

    # Se exportar por cima do proprio arquivo de referencia, evita perder o ref:
    if os.path.abspath(out_path) == os.path.abspath(ref):
        operator.report({'WARNING'}, "Exportando por cima do .pet de referencia.")

    ok = export_object(obj, out_path, ref,
                       lambda lvl, msg: operator.report({lvl}, msg))
    print('export pangya .pet em %.4f sec.' % (time.process_time() - t0))
    return {'FINISHED'} if ok else {'CANCELLED'}
