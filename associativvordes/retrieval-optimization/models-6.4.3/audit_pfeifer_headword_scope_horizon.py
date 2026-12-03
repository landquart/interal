"""Map active archival German scopes to exact official Pfeifer article locators.

The official CC BY-SA headword list licenses the locators; no article prose is
redistributed. An article link, morphology word or mentioned form is not proof
of lexical identity, historical direction, or model membership.
"""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
import gzip,json,re,subprocess,time
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from lxml import html
from inventory_model_frequency_scopes import dump,digest

PIN="c03f3abec46ce9865c5bec2651bc1d5abdaf1cbddacac3a75d1e97036f0d6762"
SOURCE="https://doi.org/10.5281/zenodo.14013687"
C=lambda x:f"contains(concat(' ', normalize-space(@class), ' '), ' {x} ')"
def extract(target,cache):
    start=time.monotonic()
    url=target["url"]
    u=urlsplit(url)
    if (u.scheme,u.hostname)!=("https","www.dwds.de") or not u.path.startswith("/wb/etymwb/"):
        raise ValueError("source locator must remain within the published dictionary")
    name=cache/(sha256(url.encode()).hexdigest()+".html")
    if not name.exists():
        try:
            raw=subprocess.run(["curl","-fsSL","--max-time","12","--retry","1","--max-filesize","2500000",url],
              capture_output=True,check=True).stdout
        except subprocess.CalledProcessError:
            return {**target,"status":"official_article_not_retrieved"}
        name.write_bytes(raw)
    else:raw=name.read_bytes()
    root=html.fromstring(raw)
    items=root.xpath(f"//*[{C('etymwb-entry')}]")
    results=[]
    for e in items:
        h=e.xpath(f".//*[{C('etymwb-orth')}]")
        names=[x.text_content().strip() for x in h]
        exact=target["word"] in names
        if not exact:continue
        pos=e.xpath(f".//*[{C('etymwb-gramgrp')}]//abbr/@title")
        mentions=e.xpath(f".//*[{C('etymwb-mentioned')}]")
        text=" ".join(e.text_content().split())
        lanes={
           "explicit_derivation_wording":bool(re.search(r"\b(?:Ableitung|abgeleitet|Weiterbildung|Nomen agentis)\b",text,re.I)),
           "explicit_composition_wording":bool(re.search(r"\b(?:Zusammensetzung|zusammengesetzt|Kompositum)\b",text,re.I)),
           "explicit_borrowing_wording":bool(re.search(r"\b(?:entlehnt|Entlehnung|übernommen|Übernahme)\b",text,re.I)),
           "competing_historical_wording":bool(re.search(r"\b(?:vielleicht|vermutlich|wohl|wahrscheinlich|umstritten)\b",text,re.I))}
        results.append(dict(heads=names,grammatical_markers=pos,mentioned_term_locators=len(mentions),shape=lanes,
                 normalized_article_sha256=sha256(text.encode()).hexdigest()))
    delay=.75-(time.monotonic()-start)
    if delay>0:time.sleep(delay)
    status=("article_names_exact_head" if len(results)==1 else
            "several_exact_head_sections" if results else "general_page_or_unrelated_head_only")
    return {**target,"status":status,"public_article_byte_sha256":sha256(raw).hexdigest(),"exact_head_sections":results}

def run(w,src,cache,limit,tag=""):
    if tag and not re.fullmatch(r"[a-z0-9_-]+",tag):raise ValueError("invalid output tag")
    tag=("."+tag) if tag else ""
    if digest(src)!=PIN:raise ValueError("Pfeifer release bytes changed")
    heads=json.loads(src.read_text());cache.mkdir(parents=True,exist_ok=True)
    r=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    a=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(a).hexdigest()!=r["scope_sha256"]:raise ValueError("archive scope drift")
    words=defaultdict(list);base=defaultdict(set);all_pos=Counter()
    for q in map(json.loads,a.splitlines()):
        if q["language"]!="de" or q["authority"]!="exact_confirmed_archive_scope":continue
        if q["role"]=="base":base[q["family"]].add(q["word"]);continue
        if q["role"] not in {"member","representative"} or not q["family"]:
            all_pos["unretained_or_unassigned_ledger_entries"]+=1
            all_pos["unretained_or_unassigned_with_pfeifer_locator"]+=int(q["word"] in heads)
            continue
        all_pos["exact_active_members"]+=1
        all_pos["proven_model_members"]+=int(bool(q["documented_model"]))
        all_pos["head_matches_in_pfeifer"]+=int(q["word"] in heads)
        if q["word"] in heads and not q["documented_model"]:
            words[q["word"]].append((q["scope"],q["family"]))
    raw=gzip.decompress((w/"raw-frequency-profiles-replayed.jsonl.gz").read_bytes())
    trace=json.loads((w/"raw-frequency-replay-receipt.json").read_text())
    if sha256(raw).hexdigest()!=trace["replay_sha256"]:raise ValueError("frequency archive drift")
    profiles={x["word"]:x for x in map(json.loads,raw.splitlines()) if x["language"]=="de"}
    def exact_evidence(x):
        return max((z[2] for a in x.get("observations",[]) for z in a["exact_rows"]),default=0)
    ceil={w:x["F_spelling_bound"][1] for w,x in profiles.items()}
    rows=[dict(word=word,url=heads[word],known_scopes=sorted(ids),active_base_terms=sorted({b for i,f in ids for b in base[f]}),
               spelling_F_upper_diagnostic_only=ceil.get(word,100),
               largest_known_exact_spelling_IPM=exact_evidence(profiles.get(word,{}))) for word,ids in words.items()]
    rows.sort(key=lambda x:(-x["largest_known_exact_spelling_IPM"],-x["spelling_F_upper_diagnostic_only"],x["word"]))
    counts=dict(all_pos,unbound_exact_article_scopes=sum(len(x["known_scopes"]) for x in rows),unbound_distinct_head_routes=len(rows))
    with ThreadPoolExecutor(max_workers=2) as e:
        out=list(e.map(lambda v:extract(v,cache),rows[:limit]))
    rec=dict(doi=SOURCE,headword_catalogue_rows=len(heads),headword_catalogue_sha256=PIN,
       german_scope_inventory=counts,fetched_priority_distinct_heads=len(out),states=dict(Counter(x["status"] for x in out)),
       new_model_assignments=0,new_freq_allocations=0,article_prose_redistributed=False,
       output_sha256=dump(w/f"pfeifer-exact-head-priority-articles{tag}.jsonl.gz",out),
       all_route_locator_sha256=dump(w/f"pfeifer-all-exact-unbound-head-locators{tag}.jsonl.gz",rows),production_changed=False)
    (w/f"pfeifer-exact-head-priority-articles{tag}-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","source","cache"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--limit",type=int,default=60)
    p.add_argument("--tag",default="")
    a=p.parse_args();run(a.work,a.source,a.cache,a.limit,a.tag)
