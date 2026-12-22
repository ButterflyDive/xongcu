# ============================================================================
#  place_map.py  -  Posiciona automaticamente todos os objetos de um mapa
#                   PangYa no Blender, lendo o .gbin (formato WEPX).
#
#  Requisitos:
#    * Blender 3.4
#    * plugin io_scene_mpet (pet-source_tools) instalado e ATIVO
#
#  Como usar:
#    1. Abra o Blender 3.4.
#    2. Aba "Scripting" (em cima). Clique em "Open" e abra este arquivo,
#       OU clique "New" e cole o conteudo.
#    3. Ajuste GBIN_PATH abaixo se quiser outra secao do mapa.
#    4. Clique em "Run Script" (o triangulo de play).
#    5. Acompanhe o progresso na janela de console do Blender
#       (Window > Toggle System Console).
#
#  Dica: na 1a vez deixe TODO_O_MAPA = False (importa so o pink_01) pra
#  conferir se a orientacao ficou certa antes de carregar o mapa inteiro.
# ============================================================================
import bpy, struct, os, time
from mathutils import Matrix
from bpy_extras.io_utils import axis_conversion

# ===================== CONFIG =====================
GBIN_PATH   = r"C:\Users\lbarc\Desktop\Abrir Map Completo\round10_spring wind\map\pink_01.gbin"
TODO_O_MAPA = False     # True = processa TODOS os .gbin da pasta 'map'
IMPORT_ANIM = False     # animacao nao interessa (deixa False = mais rapido)
# ==================================================

STRIDE = 172

def correction_matrix():
    C = axis_conversion(from_forward='Z', from_up='Y',
                        to_forward='-X', to_up='Z').to_4x4()
    C = C @ Matrix.Scale(-1, 4, (1, 0, 0)).to_4x4()
    return C

def read_cstr(data, base):
    n = len(data); j = base
    while j < n and 32 <= data[j] < 127:
        j += 1
    return data[base:j].decode('latin1')

def looks_pet(data, o):
    nm = read_cstr(data, o)
    return nm.lower().endswith('.pet') and 4 < len(nm) < 60

def find_start(data):
    # 1a posicao onde >=10 registros consecutivos de 172 bytes tem nome .pet
    n = len(data)
    for o in range(8, max(8, n - STRIDE * 10)):
        if all(looks_pet(data, o + k * STRIDE) for k in range(10)):
            return o
    return None

def parse_gbin(path):
    data = open(path, 'rb').read(); n = len(data)
    start = find_start(data)
    recs = []
    if start is None:
        print("  [!] secao de objetos nao encontrada em", path)
        return recs
    o = start
    while o + STRIDE <= n and looks_pet(data, o):
        name = read_cstr(data, o)
        m = [struct.unpack_from('<f', data, o + 80 + 4 * i)[0] for i in range(9)]
        t = [struct.unpack_from('<f', data, o + 116 + 4 * i)[0] for i in range(3)]
        W = Matrix(((m[0], m[1], m[2], t[0]),
                    (m[3], m[4], m[5], t[1]),
                    (m[6], m[7], m[8], t[2]),
                    (0.0, 0.0, 0.0, 1.0)))
        recs.append((name, W))
        o += STRIDE
    return recs

def find_model(name, search_dirs):
    low = name.lower()
    for d in search_dirs:
        p = os.path.join(d, name)
        if os.path.isfile(p):
            return p
    for d in search_dirs:               # busca case-insensitive
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.lower() == low:
                    return os.path.join(d, f)
    return None

def import_pet(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.pangya_mpet(
        filepath=path,
        files=[{"name": os.path.basename(path)}],
        axis_forward='Z', axis_up='Y',
        orient_to_forward='-X', orient_to_up='Z',
        anim_enable=IMPORT_ANIM,
        collisionBox_enable=False)
    return [o for o in bpy.data.objects if o not in before]

def place(new_objs, C, W):
    # Move a hierarquia inteira: desejado mesh.world = C @ W, atual = C
    # => pre-multiplica os objetos-raiz por P = C @ W @ C^-1
    P = C @ W @ C.inverted()
    new_set = set(new_objs)
    for o in new_objs:
        if o.parent is None or o.parent not in new_set:
            o.matrix_world = P @ o.matrix_world

def process_gbin(path, C):
    mapdir = os.path.dirname(path)
    asedir = os.path.join(os.path.dirname(mapdir), 'ase')
    search = [mapdir, asedir]
    recs = parse_gbin(path)
    print(f"\n=== {os.path.basename(path)}: {len(recs)} objetos ===")
    placed = missing = failed = 0
    seen_missing = set()
    t0 = time.time()
    for i, (name, W) in enumerate(recs):
        mp = find_model(name, search)
        if not mp:
            missing += 1
            if name not in seen_missing:
                print("  faltando (em pak compartilhado?):", name)
                seen_missing.add(name)
            continue
        try:
            objs = import_pet(mp)
            place(objs, C, W)
            placed += 1
            if placed % 20 == 0:
                print(f"  ... {placed} colocados ({time.time()-t0:.0f}s)")
        except Exception as e:
            failed += 1
            print(f"  ERRO importando {name}: {e}")
    print(f"--- {os.path.basename(path)}: colocados={placed} faltando={missing} erros={failed} ({time.time()-t0:.0f}s)")
    return placed

def main():
    C = correction_matrix()
    if TODO_O_MAPA:
        mapdir = os.path.dirname(GBIN_PATH)
        gbins = sorted(os.path.join(mapdir, f) for f in os.listdir(mapdir)
                       if f.lower().endswith('.gbin'))
    else:
        gbins = [GBIN_PATH]
    total = 0
    for g in gbins:
        total += process_gbin(g, C)
    print(f"\n##### PRONTO: {total} objetos posicionados. #####")

main()
