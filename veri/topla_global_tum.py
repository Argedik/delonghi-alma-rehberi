"""delonghi.com ürün sayfalarındaki tüm basit c_ alanlarını toplar (global.json'daki bulunmuş loc/kod ile)."""
import re, json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'

def cek(item):
    anahtar, g = item
    if not g:
        return anahtar, None
    url = f"https://www.delonghi.com/{g['_loc']}/p/{g['_kod']}.html"
    t = subprocess.run(["curl", "-sL", "-A", UA, "--max-time", "40", url], capture_output=True).stdout.decode("utf-8", "replace")
    m = re.search(r'<script id="mobify-data" type="application/json">(.*?)</script>', t, re.S)
    if not m:
        return anahtar, None
    for q in json.loads(m.group(1))['__PRELOADED_STATE__']['__reactQuery']['queries']:
        k = q.get('queryKey')
        if isinstance(k, list) and '/products/' in k and q['state'].get('data'):
            p = q['state']['data']
            return anahtar, {a: v for a, v in p.items() if a.startswith('c_') and isinstance(v, (str, int, float, bool, list)) and len(str(v)) < 400}
    return anahtar, None

g = json.load(open(sys.argv[1]))
with ThreadPoolExecutor(8) as ex:
    res = dict(ex.map(cek, g.items()))
json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
print(sum(1 for v in res.values() if v), "/", len(res))
