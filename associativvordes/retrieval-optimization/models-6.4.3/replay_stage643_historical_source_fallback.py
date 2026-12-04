"""Recover previously inaccessible historical sources, not national model assignments."""
import sys, gzip, json, concurrent.futures, re, html
from pathlib import Path
from collections import defaultdict
from hashlib import sha256
from html.parser import HTMLParser
import urllib.request, urllib.parse, unicodedata as U
import replay_stage643_public_historical_sources as first
OUT=first.OUT
ROUTES=first.ROUTES
def fold(s):return U.normalize("NFC",s).casefold()
def request(url):
    return urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Interal lexicographic research; source recovery"}),timeout=45)
def dump(name,records):
    raw="".join(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n" for r in records).encode()
    (OUT/(name+".jsonl.gz")).write_bytes(gzip.compress(raw,mtime=0));return sha256(raw).hexdigest()
def med():
    routes=[r for r in ROUTES if r[0]=="enm"]; tries=[]
    for host in ["public.websites.umich.edu","www-personal.umich.edu"]:
        url="https://"+host+"/~pfs/mec/med/headwords_202210.xml"
        r=first.fixed(("MED",url,first.XML_PIN,routes));tries.append({k:v for k,v in r.items() if k!="results"})
        if r["status"]=="locked_source_processed":break
    return {"source":"MED-mirror","attempts":tries,"results":r["results"],"status":r["status"]}
def greek():
    # Entire edition, streamed exactly once; record-level and whole-edition pins.
    routes=[r for r in ROUTES if r[0]=="grc"]; idx=defaultdict(list)
    for r in routes:idx[fold(r[1])].append(r)
    url="https://kaikki.org/dictionary/Ancient%20Greek/kaikki.org-dictionary-AncientGreek.jsonl"
    digest=sha256(); rows=0; n=0; matches=defaultdict(list)
    res={"source":"wiki-grc-stream","url":url,"source_role":"supplemental_new_edition_retrieval_only","source_independence":"Wiktionary extraction; not independent of existing Wiktionary evidence"}
    try:
        with request(url) as f:
            res.update(resolved_url=f.geturl(),etag=f.headers.get("ETag"),last_modified=f.headers.get("Last-Modified"))
            for b in f:
                rows+=1;n+=len(b);digest.update(b);a=json.loads(b)
                for r in idx.get(fold(a.get("word","")),[]):
                    if a.get("lang_code")!="grc":continue
                    matches[r].append({"word":a["word"],"line":rows,"raw_sha256":sha256(b).hexdigest(),"pos":a.get("pos"),"senses":[{"slot":i,"glosses":s.get("glosses",[]),"tags":s.get("tags",[])} for i,s in enumerate(a.get("senses",[]))],"etymology_text":a.get("etymology_text",a.get("etymology_texts",[])),"etymology_templates":a.get("etymology_templates",[]),"exact_surface":a["word"]==r[1],"casefold_match":True})
        res.update(status="new_source_processed_unapproved",rows_scanned=rows,bytes=n,sha256=digest.hexdigest(),results=[{"route":list(r),"entries":matches[r]} for r in routes])
    except Exception as e:res.update(status="unavailable_or_incomplete",error=str(e),rows_scanned_before_failure=rows,results=[])
    return res
class Page(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.stack=[];self.parts=[];self.headings=[];self.heading=None
    def handle_starttag(self,tag,attrs):
        if tag in ("h1","h2","h3"):self.heading=[tag,[]]
    def handle_endtag(self,tag):
        if self.heading and tag==self.heading[0]:
            self.headings.append(" ".join(" ".join(self.heading[1]).split()));self.heading=None
    def handle_data(self,data):
        if self.heading:self.heading[1].append(data)
        if data.strip():self.parts.append(data.strip())
def and_entry(r):
    url="https://anglo-norman.net/entry/"+urllib.parse.quote(r[1]);res={"source":"AND-"+r[1],"url":url,"source_role":"supplemental_editorial_locator","route":list(r)}
    try:
        with request(url) as f:raw=f.read();res.update(resolved_url=f.geturl(),bytes=len(raw),sha256=sha256(raw).hexdigest(),last_modified=f.headers.get("Last-Modified"))
        page=Page();page.feed(raw.decode("utf-8","replace"))
        flat=" ".join(" ".join(page.parts).split());head=r[1]
        cross=bool(re.search(r"The form\s+"+re.escape(head)+r"\s+is a cross reference",flat,re.I))
        exact=any(re.match(r"^"+re.escape(head)+r"(?:\s|\d|\(|$)",h,re.I) for h in page.headings)
        entries=[{"headings":page.headings,"cross_reference":cross,"heading_exact_match":exact,"reading_and_derivation_not_verified":True}] if cross or exact else []
        # Store only retrieval evidence; no unlicensed bulk reproduction.
        res.update(status="page_retrieved",results=[{"route":list(r),"entries":entries,"page_headings":page.headings,"cross_reference":cross}])
    except Exception as e:res.update(status="unavailable",error=str(e),results=[])
    return res
def modern(r):
    l,h=r;word=h[:1].upper()+h[1:];url="https://kaikki.org/dictionary/German/meaning/"+urllib.parse.quote(word[:1])+"/"+urllib.parse.quote(word[:2])+"/"+urllib.parse.quote(word)+".jsonl"
    return first.wiki(("wiki-de-case-"+h,url,[r]))
def run():
    xno=[r for r in ROUTES if r[0]=="xno"];de=[r for r in ROUTES if r[0]=="de"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        fs=[pool.submit(med),pool.submit(greek)]+[pool.submit(and_entry,r) for r in xno]+[pool.submit(modern,r) for r in de]
        results=[f.result() for f in fs]
    scanned=defaultdict(list);positive=defaultdict(list);receipts=[]
    for s in results:
        rr=s.pop("results")
        for r in rr:
            k=tuple(r["route"]);scanned[k].append(s["source"])
            if r["entries"]:positive[k].append(s["source"])
        s.update(rows=len(rr),positive=sum(bool(r["entries"]) for r in rr),output_sha256=dump(s["source"],rr));receipts.append(s)
    rows=[{"route":list(r),"scanned_sources":scanned.get(r,[]),"positive_sources":positive.get(r,[]),"model_assigned":False} for r in ROUTES]
    rc={"schema":"stage643-public-historical-source-recovery/2","routes":len(rows),"successful":sum(bool(r["scanned_sources"]) for r in rows),"positive":sum(bool(r["positive_sources"]) for r in rows),"route_output_sha256":dump("route-results",rows),"sources":receipts,"protected_labels_accessed":False,"production_changed":False,"new_model_decisions":0}
    (OUT/"receipt.json").write_text(json.dumps(rc,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(json.dumps(rc,ensure_ascii=False))
if __name__=="__main__":run()
