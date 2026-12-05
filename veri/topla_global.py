import re, json, sys, subprocess
from concurrent.futures import ThreadPoolExecutor
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'
LOC=["en-gb","en-ie","en-au","de-de","it-it","fr-fr","nl-nl","es-es","pl-pl","de-at","de-ch"]
ALAN=["name","c_PLPkeyFeature1","c_PLPkeyFeature2","c_PLPkeyFeature3","c_productSubtitle","c_automaticDrinks","c_coffeeRecipes","c_milkRecipes","c_coldRecipes","c_otherRecipes","c_milkSolutionFacm","c_autocappucinoSystemAvailble","c_milkSystem","c_seoLongDescription","c_summary"]
def dene(loc,kod):
    r=subprocess.run(["curl","-sL","-A",UA,"--max-time","40",f"https://www.delonghi.com/{loc}/p/{kod}.html"],capture_output=True)
    t=r.stdout.decode("utf-8","replace")
    m=re.search(r'<script id="mobify-data" type="application/json">(.*?)</script>',t,re.S)
    if not m: return None
    d=json.loads(m.group(1))
    for q in d['__PRELOADED_STATE__']['__reactQuery']['queries']:
        k=q.get('queryKey')
        if isinstance(k,list) and '/products/' in k and q['state'].get('data'):
            p=q['state']['data']
            out={a:p.get(a) for a in ALAN if p.get(a) is not None}
            out["_ek"]={a:v for a,v in p.items() if a.startswith('c_') and re.search(r'(?i)recipe|drink|milk|cold|iced|bever|cappu|frot|lattecrema',a) and a not in ALAN}
            out["_loc"]=loc; out["_kod"]=kod
            out["_url"]=f"https://www.delonghi.com/{loc}"+(p.get("c_slugUrl") or "")
            return out
    return None
def isle(grp):
    anahtar, adaylar = grp
    for loc in LOC:
        for kod in adaylar:
            r=dene(loc,kod)
            if r: return anahtar, r
    return anahtar, None
girdi=json.load(open(sys.argv[1]))
with ThreadPoolExecutor(8) as ex:
    res=dict(ex.map(isle, girdi.items()))
json.dump(res,open(sys.argv[2],"w"),ensure_ascii=False,indent=1)
for k,v in res.items(): print(k, '->', (v or {}).get('_loc'), (v or {}).get('_kod'))
