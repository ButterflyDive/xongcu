# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
# update_one.py - atualiza UMA entrada do updatelist (rapido: le so o arquivo dado).
# Reusa a base ja corrigida (updatelist_patched.bin) e mexe so no fsize/fcrc da entrada.
#
# Uso:
#   python update_one.py <fname> [caminho_do_arquivo] [base_in] [out]
# Ex (pink, lendo da pasta de instalacao):
#   python update_one.py ProjectG_Jp_Pink.pak
#
# Padroes: base/out = updatelist_patched.bin ; caminho = <install>\<fname>
import sys, re, os
from updatelist_tool import process, KEYS
from pycrc32 import file_checksum_signed

INSTALL = r'C:\Program Files (x86)\NtreevSoft\PangYa'
KEY = KEYS['jp']

def main():
    fname = sys.argv[1]
    filepath = sys.argv[2] if len(sys.argv) > 2 else os.path.join(INSTALL, fname)
    base_in = sys.argv[3] if len(sys.argv) > 3 else 'updatelist_patched.bin'
    out = sys.argv[4] if len(sys.argv) > 4 else 'updatelist_patched.bin'

    if not os.path.exists(filepath):
        raise SystemExit("ERRO: arquivo nao encontrado: %s" % filepath)

    raw = process(open(base_in, 'rb').read(), KEY, encrypt=False).decode('latin-1')
    text = raw.rstrip('\x00')

    data = open(filepath, 'rb').read()
    new_size = len(data)
    new_crc = file_checksum_signed(data)

    pat = re.compile(r'(<fileinfo\b[^>]*\bfname="' + re.escape(fname) + r'"[^>]*?)(\s*/>)')
    m = pat.search(text)
    if not m:
        raise SystemExit("ERRO: entrada '%s' nao encontrada no updatelist." % fname)

    def set_attr(s, field, val):
        return re.sub(r'(\b%s=")(-?\d+)(")' % field, r'\g<1>%s\g<3>' % val, s, count=1)

    body = set_attr(m.group(1), 'fsize', new_size)
    body = set_attr(body, 'fcrc', new_crc)
    text = text[:m.start(0)] + body + m.group(2) + text[m.end(0):]

    blob = text.encode('latin-1')
    blob += b'\x00' * ((-len(blob)) % 8)
    open(out, 'wb').write(process(blob, KEY, encrypt=True))

    print("OK: %s  fsize=%d  fcrc=%d  -> %s" % (fname, new_size, new_crc, out))

if __name__ == '__main__':
    main()
