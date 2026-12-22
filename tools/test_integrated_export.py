# test_integrated_export.py - simula o caminho do export_mpet.py INTEGRADO
# (collect -> snap_to_reference -> build_mesh_block -> assemble) FORA do Blender,
# usando um .pet ja exportado pelo Blender como "saida do collect_geometry".
# Valida que o resultado fica byte-identico ao original num round-trip.
import sys, struct
from io import BytesIO
from petlib import pet

SNAP_VTOL, SNAP_NTOL, SNAP_UTOL = 0.05, 0.05, 0.005

def split_blocks(data):
    s=BytesIO(data); out=[]
    while True:
        bid=s.read(4)
        if not bid or len(bid)<4: break
        size,=struct.unpack('<I',s.read(4)); out.append([bid,s.read(size)])
    return out

def assemble(blocks):
    o=BytesIO()
    for bid,body in blocks:
        o.write(bid); o.write(struct.pack('<I',len(body))); o.write(body)
    return o.getvalue()

def detect_ge12(blocks):
    for bid,body in blocks:
        if bid==b'VERS' and len(body)>=2:
            return (body[0],body[1])>=(1,2)
    return False

# ---- replica EXATA do build_mesh_block do export_mpet.py ----
def build_mesh_block(vertices, polygons, texmap, ge_12):
    b=bytearray()
    b+=struct.pack('<I',len(vertices))
    for (x,y,z) in vertices:
        b+=struct.pack('<3f',x,y,z); b+=struct.pack('<BB',255,0); b+=b'\x00\x00'
    b+=struct.pack('<I',len(polygons))
    for tri in polygons:
        for (vidx,nx,ny,nz,u,v) in tri:
            b+=struct.pack('<I',vidx); b+=struct.pack('<3f',nx,ny,nz)
            if ge_12: b+=struct.pack('<B',1)
            b+=struct.pack('<2f',u,v)
    for t in texmap: b+=struct.pack('<B',t&0xFF)
    if ge_12:
        for _ in polygons: b+=struct.pack('<B',0)
    return bytes(b)

# ---- replica EXATA do snap_to_reference do export_mpet.py ----
def snap_to_reference(vertices, polygons, ref_path):
    ref=pet.Puppet()
    with open(ref_path,'rb') as f: ref.load(f)
    rm=ref.meshes[0]
    if len(vertices)!=len(rm.vertices) or len(polygons)!=len(rm.polygons):
        print('  (contagem diferente - sem snap)'); return vertices, polygons
    for i,(x,y,z) in enumerate(vertices):
        rv=rm.vertices[i]
        if abs(x-rv.x)<SNAP_VTOL and abs(y-rv.y)<SNAP_VTOL and abs(z-rv.z)<SNAP_VTOL:
            vertices[i]=(rv.x,rv.y,rv.z)
    new_polys=[]
    for i,tri in enumerate(polygons):
        rpoly=rm.polygons[i]; ref_by_idx={pi.index:pi for pi in rpoly.indices}; corners=[]
        for (vidx,nx,ny,nz,u,v) in tri:
            rc=ref_by_idx.get(vidx)
            if rc is not None:
                if abs(nx-rc.nx)<SNAP_NTOL and abs(ny-rc.ny)<SNAP_NTOL and abs(nz-rc.nz)<SNAP_NTOL:
                    nx,ny,nz=rc.nx,rc.ny,rc.nz
                ru,rv2=rc.uvMapping[0].u,rc.uvMapping[0].v
                if abs(u-ru)<SNAP_UTOL and abs(v-rv2)<SNAP_UTOL: u,v=ru,rv2
            corners.append((vidx,nx,ny,nz,u,v))
        eset={c[0] for c in corners}
        if len(eset)==3 and eset=={pi.index for pi in rpoly.indices}:
            by_idx={c[0]:c for c in corners}; corners=[by_idx[pi.index] for pi in rpoly.indices]
        new_polys.append(tuple(corners))
    return vertices, new_polys

def main():
    blender_export, original = sys.argv[1], sys.argv[2]
    # 1) "collect_geometry": le o que o Blender produziu
    m=pet.Puppet()
    with open(blender_export,'rb') as f: m.load(f)
    mesh=m.meshes[0]
    vertices=[(v.x,v.y,v.z) for v in mesh.vertices]
    polygons=[tuple((pi.index,pi.nx,pi.ny,pi.nz,pi.uvMapping[0].u,pi.uvMapping[0].v) for pi in p.indices) for p in mesh.polygons]
    texmap=list(mesh.texmap)
    # 2) snap + 3) build, usando os blocos do original como referencia de estrutura
    vertices,polygons=snap_to_reference(vertices,polygons,original)
    refblocks=split_blocks(open(original,'rb').read())
    ge12=detect_ge12(refblocks)
    body=build_mesh_block(vertices,polygons,texmap,ge12)
    for blk in refblocks:
        if blk[0]==b'MESH': blk[1]=body
    out=assemble(refblocks)
    orig=open(original,'rb').read()
    print('resultado integrado:', len(out), 'bytes | original:', len(orig))
    print('BYTE-IDENTICO ao original?', out==orig)
    if out!=orig:
        n=min(len(out),len(orig)); diff=[i for i in range(n) if out[i]!=orig[i]]
        print('  bytes diferentes:',len(diff),'  1a diff offset:', diff[0] if diff else '-')

if __name__=='__main__':
    main()
