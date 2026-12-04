import urllib.request, urllib.parse, os, sys, time
D="०१२३४५६७८९"
def dv(n): return "".join(D[int(c)] for c in str(n))
CHAPTERS={1:5,2:10,3:5,4:2,5:6,6:6,7:2}
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
for b,nch in CHAPTERS.items():
    for c in range(1,nch+1):
        t=f"कामसूत्रम्/अधिकरणम् {dv(b)}/अध्यायः {dv(c)}"
        url="https://sa.wikisource.org/wiki/"+urllib.parse.quote(t)+"?action=raw"
        f=f"{out}/{b:02d}-{c:02d}.wiki"
        if os.path.exists(f) and os.path.getsize(f)>0: continue
        try:
            r=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'research/1.0'}),timeout=45)
            raw=r.read().decode('utf-8'); open(f,'w',encoding='utf-8').write(raw)
            print(f"{b}.{c}: {len(raw):7d} chars")
        except Exception as e:
            print(f"{b}.{c}: FAIL {e}")
        time.sleep(1.0)
