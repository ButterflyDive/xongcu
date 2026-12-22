# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
import struct, os, sys, mmap

KEY = [0x020A5FD4, 0x01EEBDFF, 0x02B3C6A0, 0x04F6A3E1]  # jp
DELTA = 0x61C88647
VPAD = [0xFF21,0x834F,0x675F,0x0034,0xF237,0x815F,0x4765,0x0233]

def dec_block(b):
    v0, v1 = struct.unpack('<II', b)
    s = 0xE3779B90
    for _ in range(16):
        v1 = (v1 - ((((v0<<4)^(v0>>5))+v0) ^ (s+KEY[(s>>11)&3]))) & 0xFFFFFFFF
        s = (s+DELTA) & 0xFFFFFFFF
        v0 = (v0 - ((((v1<<4)^(v1>>5))+v1) ^ (s+KEY[s&3]))) & 0xFFFFFFFF
    return struct.pack('<II', v0, v1)

def read_table(mm, sz):
    mm.seek(sz-9); tr = mm.read(9)
    list_off, count = struct.unpack('<II', tr[:8])
    assert tr[8]==0x12, "assinatura invalida"
    mm.seek(list_off); tbl = mm.read(sz-9-list_off)
    o=0; ents=[]
    for _ in range(count):
        if o+14>len(tbl): break
        hdr=bytearray(tbl[o:o+14]); o+=14
        plen=hdr[0]; typ=hdr[1]
        packed=struct.unpack_from('<I',hdr,6)[0]
        hi=typ&0xF0
        if hi==0x20:  # XTEA: decrypt offset+real block, and name
            blk=dec_block(bytes(hdr[2:6]+hdr[10:14]))
            offset=struct.unpack_from('<I',blk,0)[0]
            real=struct.unpack_from('<I',blk,4)[0]
            nb=tbl[o:o+plen]; o+=plen
            dec=bytearray()
            for k in range(0,(plen//8)*8,8): dec+=dec_block(bytes(nb[k:k+8]))
            end=len(dec)
            while end>0 and dec[end-1] in (0xCD,0x00): end-=1
            name=dec[:end].decode('latin1').replace('\\','/')
        else:
            offset=struct.unpack_from('<I',hdr,2)[0]
            real=struct.unpack_from('<I',hdr,10)[0]
            nb=tbl[o:o+plen]
            if hi==0x10 or hi==0:
                o+=plen+1; real^=0x71; name=bytes(b^0x71 for b in nb).decode('latin1').replace('\\','/')
            else:
                o+=plen+1; name=bytes(nb).decode('latin1').replace('\\','/')
        ents.append((name,typ,offset,packed,real))
    return ents

def decompress(mm, typ, offset, packed, real):
    ft=typ&0x0F
    if ft==0: return mm[offset:offset+packed]
    out=bytearray(); j=0; counter=0; seq=0; realseq=0
    while j<packed:
        if counter==0:
            seq=mm[offset+j]; realseq=seq; j+=1
            if ft==3: seq^=0xC8
        else: seq>>=1
        if seq&1:
            value=mm[offset+j]|(mm[offset+j+1]<<8); j+=2
            if ft==3: value^=VPAD[(realseq>>3)&7]
            backoff=value&0xFFF; size=(value>>12)+2; src=len(out)-backoff
            for k in range(size): out.append(out[src+k])
        else:
            out.append(mm[offset+j]); j+=1
        counter=(counter+1)&7
    return bytes(out)

pak=sys.argv[1]; substr=sys.argv[2]; outroot=sys.argv[3] if len(sys.argv)>3 else None
sz=os.path.getsize(pak)
f=open(pak,'rb'); mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
ents=read_table(mm,sz)
sel=[e for e in ents if substr in e[0].lower() and not e[0].lower().endswith('/')
     and '.' in os.path.basename(e[0])]
total=sum(e[4] for e in sel)
print(f"pak tem {len(ents)} arquivos; {len(sel)} batem '{substr}'; total descomprimido ~{total/1048576:.1f} MB")
if outroot is None:
    print("(dry-run: passe a pasta destino como 3o arg para extrair)")
else:
    n=0
    for name,typ,offset,packed,real in sel:
        # caminho relativo a partir de 'texture_dds'
        idx=name.lower().find('texture_dds')
        rel=name[idx:] if idx>=0 else os.path.basename(name)
        dst=os.path.join(outroot,rel.replace('/',os.sep))
        os.makedirs(os.path.dirname(dst),exist_ok=True)
        data=decompress(mm,typ,offset,packed,real)
        open(dst,'wb').write(data)
        n+=1
        if n%200==0: print(f"  ... {n}/{len(sel)}")
    print(f"extraidos {n} arquivos para {outroot}")
mm.close(); f.close()
