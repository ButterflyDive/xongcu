# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
# scan_updatelist.py - compara cada entrada do updatelist com os arquivos reais
# da pasta de instalacao do PangYa e reporta batem/divergem/faltando.
import re, os, sys
from updatelist_tool import process, KEYS
from pycrc32 import file_checksum_signed

INSTALL = r'C:\Program Files (x86)\NtreevSoft\PangYa'
enc_in = sys.argv[1] if len(sys.argv) > 1 else 'updatelist_patched.bin'

xml = process(open(enc_in, 'rb').read(), KEYS['jp'], encrypt=False).decode('latin-1')
entries = re.findall(r'<fileinfo\b[^>]*/>', xml)
print('updatelist:', enc_in, '| total de entradas:', len(entries))

def rel_path(fdir, fname):
    rel = (fdir.replace('\\', '/').strip('/') + '/' + fname).strip('/')
    return rel

match = mismatch = missing = 0
mism = []
for e in entries:
    fname = re.search(r'fname="([^"]*)"', e).group(1)
    fd = re.search(r'fdir="([^"]*)"', e)
    fdir = fd.group(1) if fd else ''
    fsize = int(re.search(r'fsize="(-?\d+)"', e).group(1))
    fcrc = int(re.search(r'fcrc="(-?\d+)"', e).group(1))
    rel = rel_path(fdir, fname)
    path = os.path.join(INSTALL, rel.replace('/', os.sep))
    if not os.path.exists(path):
        missing += 1
        continue
    data = open(path, 'rb').read()
    if len(data) == fsize and file_checksum_signed(data) == fcrc:
        match += 1
    else:
        mismatch += 1
        mism.append((rel, fsize, len(data), fcrc, file_checksum_signed(data)))

print('  batem       :', match)
print('  divergem    :', mismatch)
print('  nao no disco :', missing)
print()
print('=== DIVERGENTES ===')
for rel, es, ds, ec, dc in mism:
    flag = 'SIZE' if es != ds else 'CRC '
    print('  [%s] %-30s updatelist(size=%d crc=%d)  disco(size=%d crc=%d)' % (flag, rel, es, ec, ds, dc))
