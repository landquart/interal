"""Recover original FrequencyWords source state, lemmatization and final filter deltas."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal,ROUND_HALF_UP
import gzip,json,re
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import digest,dump

SETS=(("2016","es"),("2018","es"),("2016","it"),("2018","it"),("2018","fr"))
TRACK={"es":{"valor","valorar","audicionar","audición","auditoría","auditorio","evaluación","evaluar"},
       "it":{"radioaudizione","audizione","finale","finalità","finalista","sanità"},
       "fr":{"sanité","sanitariser","santé","sanitaire"}}
M=Decimal(1_000_000);Q=Decimal("0.000001")
BAD=set("0123456789._/@\\|=+*#[]{}<>~^`$%&;:,!?()\"“”«»")
def valid(w):return bool(w) and len(w)<=45 and w.isalpha() and not any(x in BAD for x in w)
def load(data):
    return {w:(int(r),x) for r,e in json.loads(data).items() for w,x in e.items()}
def go(l,y,package,wheel,src,repo,pin):
    n=f"hermit_{y}_{l}_full_lemmatized_ipm6_spacy_lookup"
    with ZipFile(package) as z:
        raw=z.read("out/"+n+".json")
        script=z.read("scripts/process_one_spacy_lookup_fast.py")
        mann=z.read("reports/manifest_rows.tsv").decode()
    source=src/f"{y}-{l}.txt"
    man=next(x.split("\t") for x in mann.splitlines() if x.startswith(f"hermit_{y}_{l}_full.txt"))
    if sha256(raw).hexdigest()!=man[-1] or digest(source)!=pin["original_sha256"]:
        raise ValueError("the historical package or source doesn't match the approved provenance pins")
    with ZipFile(wheel) as q:
        lc=q.read(f"spacy_lookups_data/data/{l}_lemma_lookup.json.gz")
    lemma=json.loads(gzip.decompress(lc));heads=TRACK[l]
    summary=Counter(); witnesses=defaultdict(list);rows=0
    for rows,b in enumerate(source.open("rb"),1):
        w,n0=b.decode("utf8",errors="ignore").strip().rsplit(maxsplit=1)
        a=w.lower().strip(); c=int(n0)
        if not valid(a):continue
        v=lemma.get(a) or a
        if isinstance(v,(list,tuple)):v=v[0] if v else a
        k=str(v).lower().strip()
        if not valid(k):k=a
        summary[k]+=c
        if k in heads or a in heads:witnesses[k].append((rows,a,c))
    den=sum(summary.values())
    if den!=int(man[5]) or rows!=int(man[2]):raise ValueError("unmatched original source census")
    base=load(raw)
    cleaned_path=repo/"frequency lists"/l/(n+"_cleaned_v8.json")
    if digest(cleaned_path)!=pin["approved_sha256"]:raise ValueError("wrong locked approved source")
    current=load(cleaned_path.read_bytes())
    predict={w:float((Decimal(c)*M/Decimal(den)).quantize(Q,rounding=ROUND_HALF_UP)) for w,c in summary.items()}
    fresh={str(i):{w:predict[w]} for i,(w,_) in enumerate(sorted(summary.items(),key=lambda kv:(-kv[1],kv[0])),1)}
    check=sha256(json.dumps(fresh,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    r={"language":l,"edition":y,"source":pin["approved_path"],"public_token_rows":rows,"original_actual_denominator":den,
       "archive_lookup_table_sha256":sha256(lc).hexdigest(),"historical_script_sha256":sha256(script).hexdigest(),
       "published_uncleaned_sha256":man[-1],"reconstructed_uncleaned_sha256":check,
       "byte_identical_uncleaned":man[-1]==check,
       "uncleaned_headwords":len(base),"approved_cleaned_headwords":len(current),
       "uncleaned_amounts_equal":sum(base.get(w,(None,None))[1]==v for w,v in predict.items()),
       "cleaned_amounts_unchanged":sum(base.get(w,(None,None))[1]==v[1] for w,v in current.items()),
       "cleaned_new_spelling_rows":sum(w not in base for w in current),"heads":{}}
    for w in sorted(heads):
        r["heads"][w]=dict(original_contributors=witnesses.get(w,[]),replayed_ipm=predict.get(w),
              historical_intermediate=base.get(w),approved_cleaned=current.get(w),
              certified_named_lexeme_pos=False)
    return r
def run(work,package,wheel,src,repo):
    pin=json.loads((work/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]
    with ProcessPoolExecutor(max_workers=2) as e:
        results=[e.submit(go,l,y,package,wheel,src,repo,pin[f"{y}-{l}"]) for y,l in SETS]
        out=[]
        for f in results:
            r=f.result();out.append(r)
            print(r["edition"],r["language"],r["byte_identical_uncleaned"],r["cleaned_amounts_unchanged"],flush=True)
    c={"historical_package_sha256":digest(package),"source_editions":len(out),
       "exact_intermediate_sources":sum(r["byte_identical_uncleaned"] for r in out),
       "changed_approved_sources":False,"independent_lexeme_POS_binding":False,"production_changed":False,
       "output_sha256":dump(work/"hermit-lookup-final-filter-provenance.jsonl.gz",out)}
    (work/"hermit-lookup-final-filter-provenance-receipt.json").write_text(json.dumps(c,indent=2,sort_keys=True)+"\n")
    print(c,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","package","wheel","src","repo"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.package,a.wheel,a.src,a.repo)
