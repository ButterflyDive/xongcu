# make_updatelist_full.py - regenera o updatelist INTEIRO fazendo cada entrada
# casar com o arquivo real na pasta de instalacao do PangYa. Assim TODOS os paks
# (modificados ou de versao diferente) passam na trava de integridade do cliente.
#
# Uso: python make_updatelist_full.py [updatelist_in.bin] [updatelist_out.bin]
#
# - Para cada <fileinfo> cujo arquivo existe no INSTALL dir: recalcula fsize+fcrc.
# - Entradas de arquivos ausentes no disco ficam intactas (o cliente nao os checa).
# - Padding nativo: null-bytes no final ate multiplo de 8 (requisito do XTEA).
import re, os, sys
from updatelist_tool import process, KEYS
from pycrc32 import file_checksum_signed

INSTALL = r'C:\Program Files (x86)\NtreevSoft\PangYa'
KEY = KEYS['jp']
enc_in = sys.argv[1] if len(sys.argv) > 1 else 'updatelist_jp.bin'
enc_out = sys.argv[2] if len(sys.argv) > 2 else 'updatelist_patched.bin'

raw = process(open(enc_in, 'rb').read(), KEY, encrypt=False).decode('latin-1')
text = raw.rstrip('\x00')          # remove padding nativo; sobra o XML puro
assert '</updatefiles>' in text[-40:], 'XML nao termina em </updatefiles>: %r' % text[-40:]

def set_attr(block, field, val):
    return re.sub(r'(\b%s=")(-?\d+)(")' % field, r'\g<1>%s\g<3>' % val, block, count=1)

updated = skipped_missing = unchanged = 0
changes = []

def repl(m):
    global updated, skipped_missing, unchanged
    block = m.group(0)
    fname = re.search(r'fname="([^"]*)"', block).group(1)
    fd = re.search(r'fdir="([^"]*)"', block)
    fdir = fd.group(1) if fd else ''
    rel = (fdir.replace('\\', '/').strip('/') + '/' + fname).strip('/')
    path = os.path.join(INSTALL, rel.replace('/', os.sep))
    if not os.path.exists(path):
        skipped_missing += 1
        return block
    data = open(path, 'rb').read()
    new_size, new_crc = len(data), file_checksum_signed(data)
    old_size = int(re.search(r'fsize="(-?\d+)"', block).group(1))
    old_crc = int(re.search(r'fcrc="(-?\d+)"', block).group(1))
    nb = set_attr(block, 'fsize', new_size)
    nb = set_attr(nb, 'fcrc', new_crc)
    if old_size != new_size or old_crc != new_crc:
        updated += 1
        changes.append((rel, old_size, new_size, old_crc, new_crc))
    else:
        unchanged += 1
    return nb

text = re.sub(r'<fileinfo\b[^>]*/>', repl, text)

# padding nativo: null-bytes ate multiplo de 8
data_out_plain = text.encode('latin-1')
pad = (-len(data_out_plain)) % 8
data_out_plain += b'\x00' * pad
assert len(data_out_plain) % 8 == 0

out = process(data_out_plain, KEY, encrypt=True)
open(enc_out, 'wb').write(out)

print('=== alteracoes (entradas corrigidas p/ casar com o disco) ===')
for rel, os_, ns, oc, nc in changes:
    print('  %-30s  size %d->%d   crc %d->%d' % (rel, os_, ns, oc, nc))
print()
print('atualizadas      :', updated)
print('ja casavam       :', unchanged)
print('ausentes no disco:', skipped_missing)
print('XML %d bytes (+%d null pad) -> %d cifrado: %s' % (len(text), pad, len(out), enc_out))
