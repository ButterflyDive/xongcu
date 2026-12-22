# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
# fetch_updatelist.py - baixa o updatelist do SEU servidor.
# A URL muda de servidor para servidor, mas o arquivo sempre se chama "updatelist".
# Caminhos comuns: http://<servidor>/pangya/season4/patch/updatelist
#
# Uso: python fetch_updatelist.py <url> [saida=updatelist_patched.bin]
import sys, urllib.request

def main():
    if len(sys.argv) < 2:
        raise SystemExit("uso: python fetch_updatelist.py <url> [saida]")
    url = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'updatelist_patched.bin'
    req = urllib.request.Request(url, headers={'User-Agent': 'PangYaMapToolkit'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    open(out, 'wb').write(data)
    print("baixado %d bytes de %s -> %s" % (len(data), url, out))

if __name__ == '__main__':
    main()
