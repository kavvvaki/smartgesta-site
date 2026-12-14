"""Best Buy (США): официальные рендеры Apple в карточках товара — много ракурсов на белом фоне.
search <dir> <models.json>  → bby_skus.json  {id: {colour: sku}}  + media/fetch_bby_pdp.txt
pdp <dir> → bby_imgs.json {sku: [[url, alt], ...]}"""
import json, re, sys, os, glob, urllib.parse
def blobs(s):
    s = s.replace('\\"', '"').replace('\\u002F', '/')
    return s
def search(d, models):
    M = json.load(open(models)); out = {}; urls = []
    for m in M:
        q = "Apple " + m['name'].replace('(2nd generation)', 'SE 2020').replace('iPhone SE SE', 'iPhone SE').replace('(3rd generation)', '3rd generation')
        f = os.path.join(d, re.sub(r'[^A-Za-z0-9]', '_', "www.bestbuy.com/site/searchpage.jsp?st=" + urllib.parse.quote_plus(q)) + '.html')
        if not os.path.exists(f): continue
        s = blobs(open(f, errors='ignore').read())
        want = m['name'].replace('(2nd generation)', '').replace('(3rd generation)', '').strip()
        cols = {}
        for t in re.finditer(r'"title":"Apple - (iPhone[^"]+?)"', s):
            title = t.group(1)
            base = re.sub(r'\s+\d+GB.*|\s+\(.*', '', title).strip()
            if base.lower() != want.lower(): continue
            seg = s[t.start(): t.start() + 6000]
            for v in re.finditer(r'"featuredSKU":\{"skuId":"(\d+)".{0,400}?"value":"([^"]+)"', seg):
                cols.setdefault(v.group(2), v.group(1))
        if cols:
            out[str(m['id'])] = cols
            urls += [f"https://www.bestbuy.com/site/{k}.p?skuId={k}" for k in cols.values()]
    json.dump(out, open('bby_skus.json', 'w'), indent=1)
    open('media/fetch_bby_pdp.txt', 'w').write("\n".join(dict.fromkeys(urls)) + "\n")
    print(len(out), 'models', len(urls), 'skus')
def pdp(d):
    out = {}
    for f in glob.glob(os.path.join(d, '*.html')):
        sku = re.search(r'skuId_(\d+)', f)
        if not sku: continue
        s = blobs(open(f, errors='ignore').read())
        L = []
        for mm in re.finditer(r'"(?:piscesHref|href)":"(https://pisces\.bbystatic\.com/image2/BestBuy_US/images/products/[^"?;]+)"[^{}]{0,300}?"altText":"([^"]*)"', s):
            if mm.group(1) not in [x[0] for x in L]: L.append([mm.group(1), mm.group(2)])
        out[sku.group(1)] = L
    json.dump(out, open('bby_imgs.json', 'w'), indent=1); print(len(out), 'pdp', sum(map(len, out.values())), 'images')
if __name__ == '__main__':
    if sys.argv[1] == 'search': search(sys.argv[2], sys.argv[3])
    else: pdp(sys.argv[2])
