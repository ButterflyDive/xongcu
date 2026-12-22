# free signals: https://194-242-56-10.sslip.io/m/gh
# make_updatelist.py - gera um updatelist modificado com fsize + fcrc corretos
# de um .pak (ou qualquer arquivo) atualizado, pronto pra servir no lugar do original.
#
# Uso:
#   python make_updatelist.py <updatelist_cifrado_in> <updatelist_cifrado_out> <fname> <arquivo> [regiao]
# Ex:
#   python make_updatelist.py updatelist_jp.bin updatelist_patched.bin ProjectG_Jp_Pink.pak "C:\...\ProjectG_Jp_Pink.pak"
#
# Recalcula o fcrc com o CRC32 proprietario do PangYa (pycrc32) e ajusta o fsize.
# Mantem o total do XML multiplo de 8 (requisito do XTEA) com padding de espacos.
import sys, re
from updatelist_tool import process, KEYS
from pycrc32 import file_checksum_signed

def main():
    enc_in, enc_out, fname, filepath = sys.argv[1:5]
    region = sys.argv[5] if len(sys.argv) > 5 else 'jp'
    key = KEYS[region]

    enc = open(enc_in, 'rb').read()
    xml = process(enc, key, encrypt=False)
    text = xml.decode('latin-1')
    orig_len = len(text)

    data = open(filepath, 'rb').read()
    new_size = len(data)
    new_crc = file_checksum_signed(data)

    pat = re.compile(r'(<fileinfo\b[^>]*\bfname="' + re.escape(fname) + r'"[^>]*?)(\s*/>)')
    m = pat.search(text)
    if not m:
        raise SystemExit("ERRO: entrada '%s' nao encontrada." % fname)
    body, close = m.group(1), m.group(2)

    def setattr_(s, field, val):
        return re.sub(r'(\b%s=")(-?\d+)(")' % field, r'\g<1>%s\g<3>' % val, s, count=1)

    old_block = m.group(0)
    new_body = setattr_(body, 'fsize', new_size)
    new_body = setattr_(new_body, 'fcrc', new_crc)
    new_block = new_body + close

    text = text[:m.start(0)] + new_block + text[m.end(0):]

    # mantem o total multiplo de 8 (XTEA): ajusta com espacos antes do '/>' editado.
    pad_needed = (-len(text)) % 8
    if pad_needed:
        i = text.index(new_block) + len(new_body)
        text = text[:i] + (' ' * pad_needed) + text[i:]
    assert len(text) % 8 == 0, "total nao multiplo de 8"

    out = process(text.encode('latin-1'), key, encrypt=True)
    open(enc_out, 'wb').write(out)

    print("Arquivo: %s" % fname)
    print("  fsize: %d   fcrc: %d" % (new_size, new_crc))
    print("  bloco antigo : %s" % old_block.strip())
    print("  bloco novo   : %s" % new_block.strip())
    print("  XML %d -> %d bytes | cifrado salvo: %s (%d bytes)" % (orig_len, len(text), enc_out, len(out)))

if __name__ == '__main__':
    main()
