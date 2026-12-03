"""Census the public DiCCA-XV index and preserve exact scope and original history witnesses."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hashlib import sha256
from urllib.parse import urljoin
import gzip,json,re,subprocess,time,unicodedata as U
from lxml import html
from inventory_model_frequency_scopes import dump

HOST="https://stel.ub.edu"
PAGES=re.compile(r'/diccaxv/listings/NeologismsIndex/page(?::|%3A)(\d+)/myLanguage(?::|%3A)es')
NATIVE=re.compile(r"^(?:d[eé]rivad[oa]|formad[oa])\s+de\s+([\wáéíóúñü-]+)",re.I)
LATIN=re.compile(r"^(?:tomado|tomada|heredado|heredada|procedente)\s+del latín(?:\s+(?:vulgar|clásico|tardío|medieval))?\s+([\wéíóúáãĒĪŪĀŌēīūāō-]+)",re.I)
MAY=re.compile(r"\b(?:quiz[aá]s?|posiblemente|probablemente|tal vez|posible|hip[oó]tesis|o bien)\b",re.I)
GENDER=re.compile(r"^([\wáéíóúñü-]+)\s+-(?:a|o|esa|ora)$",re.I)

def norm(s):return U.normalize("NFC",s.strip().casefold())
def get(cache,page):
    u=HOST+f"/diccaxv/listings/NeologismsIndex/page%3A{page}/myLanguage%3Aes"
    file=cache/(str(page)+".html"); start=time.monotonic()
    if file.exists():r=file.read_bytes()
    else:
        try:r=subprocess.run(["curl","-fsSL","--max-time","15","--retry","1","--max-filesize","1500000",u],capture_output=True,check=True).stdout
        except subprocess.CalledProcessError:return (page,u,None,None,[])
        file.write_bytes(r)
        delay=1.0-(time.monotonic()-start)
        if delay>0:time.sleep(delay)
    d=html.fromstring(r);last=max((int(z[1]) for a in d.xpath('//a/@href') if (z:=PAGES.fullmatch(a))),default=0)
    items=[]
    for t in d.xpath("//tr[@class='even' or @class='odd']"):
        td=t.xpath("./td")
        if len(td)!=4:raise ValueError("expected four author columns")
        values=[" ".join(x.text_content().split()) for x in td]
        links=td[0].xpath("./a/@href")
        if not links:links=td[0].xpath(".//a/@href")
        if len(links)!=1 or not links[0].startswith("/diccaxv/dictionary/SearchLemasSelected/"):
            raise ValueError(("invalid official lexical record",page,links))
        items.append((urljoin(HOST,links[0]),values))
    return (page,u,last,sha256(r).hexdigest(),items)

def run(w,cache):
    cache.mkdir(exist_ok=True)
    start=get(cache,1); n=start[2]
    if n!=348:raise ValueError("official history index size changed")
    b=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    p=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(b).hexdigest()!=p["scope_sha256"]:raise ValueError("archive scope ledger changed")
    word=defaultdict(list); bases=defaultdict(set)
    for q in map(json.loads,b.splitlines()):
        if q["language"]!="es" or q["authority"]!="exact_confirmed_archive_scope":continue
        if q["role"]=="base":bases[q["family"]].add(norm(q["word"]))
        elif q["role"] in {"member","representative"}:
            word[norm(q["word"])].append([q["scope"],q["family"]])
    out=[];errors=[]; identifiers=set();c=Counter();pages=[]
    with ThreadPoolExecutor(max_workers=4) as e:
        for page,url,last,pin,rows in e.map(lambda x:get(cache,x),range(1,n+1)):
            if not pin:
                errors.append(page);continue
            if not rows or last>n:raise ValueError("official table failed to provide expected records")
            pages.append([page,pin,len(rows)])
            for pos,(item,v) in enumerate(rows,1):
                if item in identifiers:raise ValueError(("duplicated official lexical identifier",page,item))
                identifiers.add(item)
                g=GENDER.fullmatch(v[0]); key=norm(g[1] if g else v[0])
                if key not in word:continue
                cue=None; alternatives=bool(MAY.search(v[1]))
                z=NATIVE.search(v[1]);l=LATIN.search(v[1])
                if z:cue={"kind":"direct_named_spanish_base","literal_base":z[1],"same_family_base_scopes":sorted({f for i,f in word[key] if norm(z[1]) in bases[f]})}
                if l:cue={"kind":"direct_named_latin_donor","literal_base":l[1]}
                c["history_cue_"+cue["kind"] if cue else "unresolved_other_history"]+=1
                out.append(dict(printed_head=v[0],exact_comparison_head=key,archive_scopes=word[key],has_printed_adjective_alternating_ending=bool(g),
                  dictionary_identifier=item,index_page=url,index_row=pos,original_row_prose_sha256=sha256(v[1].encode()).hexdigest(),
                  directly_named_history=cue,reviewed_exact_current_reading=False,alternatives_visible=alternatives,new_model_assigned=False))
            if page%30==0:print("DiCCA-XV pages verified",page,"history rows",len(identifiers),flush=True)
    rec=dict(publisher=HOST+"/diccaxv/",expected_pages=n,complete_public_index_retrieved=len(pages)==n,
        pages_retrieved=len(pages),omitted_pages=errors,all_publisher_lexical_ids_seen=len(identifiers),
        lexical_witness_routes=len(out),cue_counts=dict(c),index_page_sha256=pages,
        source_archive_ledger_sha256=p["scope_sha256"],new_model_assignments=0,production_changed=False,
        output_sha256=dump(w/"spanish-dicca-current-scope-index-witnesses.jsonl.gz",out))
    (w/"spanish-dicca-current-scope-index-witnesses-receipt.json").write_text(json.dumps(rec,sort_keys=True,indent=2)+"\n")
    print({k:v for k,v in rec.items() if k!="index_page_sha256"},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","cache"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache)
