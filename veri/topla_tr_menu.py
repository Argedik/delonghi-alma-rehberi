import re, html, json, sys, subprocess, urllib.parse
from concurrent.futures import ThreadPoolExecutor
KOK = "/home/gedikas/Masaüstü/delonghi-rehberi"
BASE = "https://shop.delonghi.com.tr"
def get(u):
    r = subprocess.run(["curl","-sL","-A","Mozilla/5.0","--max-time","30",u],capture_output=True)
    return r.stdout.decode("utf-8","replace")
def metin(x):
    return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",x))).strip()
def parse(t):
    out = {"kartlar": [], "ekstra": [], "aciklama": ""}
    for m in re.finditer(r'<div class="dl-bev__card [^"]*">(.*?)</ul>', t, re.S):
        b = m.group(1)
        temp = metin(re.search(r'dl-bev__temp">(.*?)<', b).group(1))
        kind = metin(re.search(r'dl-bev__kind">(.*?)<', b).group(1))
        chips = [metin(c).rstrip(",").strip() for c in re.findall(r'dl-bev__chip">(.*?)</li>', b)]
        out["kartlar"].append([temp, kind, chips])
    e = re.search(r'dl-bev__extra">(.*?)</ul>', t, re.S)
    if e:
        out["ekstra"] = [metin(c) for c in re.findall(r'dl-bev__chip">(.*?)</li>', e.group(1))]
    d = re.search(r'id="dl-desc[^"]*"(.*?)<div class="dl-tab-pane"', t, re.S)
    if d: out["aciklama"] = metin(re.sub(r"<script.*?</script>|<style.*?</style>","",d.group(1),flags=re.S))
    sp = re.search(r'tech-spec-content">(.*?)</div>\s*</div>', t, re.S)
    out["spec"] = [metin(li) for li in re.findall(r"<li>(.*?)</li>", sp.group(1), re.S)] if sp else []
    return out
def url_bul(kod):
    t = get(BASE + "/arama?q=" + urllib.parse.quote(kod))
    i = t.find(">" + kod + "<")
    if i < 0: return None
    hrefs = list(re.finditer(r'href="(/[^"#?]+)"', t[:i]))
    return hrefs[-1].group(1) if hrefs else None
def isle(kod):
    u = url_bul(kod)
    if not u: return kod, None
    t = get(BASE + u)
    r = parse(t); r["u"] = BASE + u
    return kod, r
kodlar = sys.argv[1:]
with ThreadPoolExecutor(6) as ex:
    res = dict(ex.map(isle, kodlar))
print(json.dumps(res, ensure_ascii=False))
