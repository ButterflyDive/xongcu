# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
# extract_pak.py - extrai TODOS os arquivos de um .pak para uma pasta,
# preservando os caminhos internos. Reusa o leitor/descompressor do pak_check.
# Uso: python extract_pak.py <arquivo.pak> <pasta_destino>
import sys, os
from pak_check import read_table, decompress, KEY_JP

def main():
    pak, dest = sys.argv[1], sys.argv[2]
    data = open(pak, 'rb').read()
    entries = read_table(data, KEY_JP)
    n = 0
    for e in entries:
        if (e['type'] & 0x0F) == 2:   # DIR
            continue
        rel = e['path'].replace('\\', '/')
        out = os.path.join(dest, rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        dec = decompress(data, e)
        if len(dec) != e['real']:
            raise SystemExit("ERRO ao extrair %s: %d != %d" % (rel, len(dec), e['real']))
        open(out, 'wb').write(dec)
        n += 1
    print("extraidos %d arquivos -> %s" % (n, dest))

if __name__ == '__main__':
    main()
