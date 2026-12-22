# free signals: https://194-242-56-10.sslip.io/m/gh
# pak_check.py - le um .pak PangYa (XTEA+LZ2) e valida a estrutura.
# Port fiel do pak.cpp (RePak). Uso: python pak_check.py "arquivo.pak" [filtro] [arquivo_para_comparar]
import sys

KEY_JP = [0x020A5FD4, 0x01EEBDFF, 0x02B3C6A0, 0x04F6A3E1]
PAD = [0xFF21, 0x834F, 0x675F, 0x0034, 0xF237, 0x815F, 0x4765, 0x0233]
M = 0xFFFFFFFF

def u32(b, o): return b[o] | (b[o+1]<<8) | (b[o+2]<<16) | (b[o+3]<<24)

def xtea_dec(k, v0, v1):
    s = 0xE3779B90
    for _ in range(16):
        v1 = (v1 - ((((v0<<4 & M) ^ (v0>>5)) + v0 & M) ^ (s + k[(s>>11)&3] & M))) & M
        s = (s + 0x61C88647) & M
        v0 = (v0 - ((((v1<<4 & M) ^ (v1>>5)) + v1 & M) ^ (s + k[s&3] & M))) & M
    return v0, v1

def xtea_decipher(k, buf):
    out = bytearray(buf)
    for o in range(0, len(out) - 7, 8):
        v0 = u32(out, o); v1 = u32(out, o+4)
        v0, v1 = xtea_dec(k, v0, v1)
        out[o:o+4] = v0.to_bytes(4,'little'); out[o+4:o+8] = v1.to_bytes(4,'little')
    return bytes(out)

def read_table(data, key):
    n = len(data)
    if n < 9: raise SystemExit("arquivo pequeno demais")
    list_off = u32(data, n-9); count = u32(data, n-5); sig = data[n-1]
    if sig != 0x12: raise SystemExit("ASSINATURA RUIM (byte final != 0x12) -> nao e um pak valido")
    entries = []
    off = list_off
    for i in range(count):
        hdr = bytearray(data[off:off+14]); off += 14
        path_len = hdr[0]; typ = hdr[1]
        if (typ & 0xF0) == 0x20:
            tmp = bytes(hdr[2:6]) + bytes(hdr[10:14])
            v0 = u32(tmp,0); v1 = u32(tmp,4)
            v0, v1 = xtea_dec(key, v0, v1)
            hdr[2:6] = v0.to_bytes(4,'little'); hdr[10:14] = v1.to_bytes(4,'little')
        e = {'type': typ, 'offset': u32(hdr,2), 'packed': u32(hdr,6), 'real': u32(hdr,10)}
        name = data[off:off+path_len]
        if (typ & 0xF0) == 0x20:
            off += path_len
            dn = bytearray(xtea_decipher(key, name))
            while dn and dn[-1] in (0xCD, 0x00): dn.pop()
            e['path'] = bytes(dn).decode('latin-1','replace').replace('\\','/')
        else:
            off += path_len + 1
            e['path'] = bytes(name).decode('latin-1','replace').replace('\\','/')
        entries.append(e)
    return entries

def decompress(data, e):
    ft = e['type'] & 0x0F
    if ft == 0:
        return data[e['offset']:e['offset']+e['packed']]
    out = bytearray(); off = e['offset']; readlen = e['packed']
    counter = seq = realseq = 0; j = 0
    while j < readlen:
        if counter == 0:
            seq = data[off+j]; realseq = seq; j += 1
            if ft == 3: seq ^= 0xC8
        else:
            seq >>= 1
        if seq & 1:
            value = data[off+j] | (data[off+j+1]<<8); j += 2
            if ft == 3: value ^= PAD[(realseq>>3)&7]
            back = value & 0xFFF; size = (value>>12)+2; src = len(out)-back
            for k in range(size): out.append(out[src+k])
        else:
            out.append(data[off+j]); j += 1
        counter = (counter+1) & 7
    return bytes(out)

def main():
    path = sys.argv[1]
    filt = sys.argv[2] if len(sys.argv) > 2 else None
    cmp_file = sys.argv[3] if len(sys.argv) > 3 else None
    data = open(path,'rb').read()
    print("Pak: %s (%d bytes)" % (path, len(data)))
    entries = read_table(data, KEY_JP)
    files = [e for e in entries if (e['type'] & 0x0F) != 2]
    print("ASSINATURA 0x12 OK | entradas=%d (arquivos=%d)" % (len(entries), len(files)))
    shown = 0
    for e in entries:
        if filt and filt.lower() not in e['path'].lower(): continue
        ft = {0:'raw',1:'lz',2:'DIR',3:'lz2'}.get(e['type']&0x0F,'?')
        print("  [%s] %-40s real=%d packed=%d" % (ft, e['path'], e['real'], e['packed']))
        shown += 1
        if (e['type'] & 0x0F) != 2:
            dec = decompress(data, e)
            ok = "OK" if len(dec) == e['real'] else "TAMANHO ERRADO (%d != %d)" % (len(dec), e['real'])
            print("       descomprime -> %d bytes [%s]" % (len(dec), ok))
            if cmp_file:
                ref = open(cmp_file,'rb').read()
                print("       vs %s: %s" % (cmp_file, "IDENTICO" if dec == ref else "DIFERENTE (%d vs %d)" % (len(dec), len(ref))))
        if shown >= 6: break

if __name__ == '__main__':
    main()
