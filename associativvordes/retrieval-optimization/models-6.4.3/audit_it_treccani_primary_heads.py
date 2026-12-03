"""Retrieve exact publicly displayed Treccani vocabulary headings without copying prose."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote,unquote,urlsplit
import gzip,json,re,subprocess,time,unicodedata
from lxml import html
from inventory_model_frequency_scopes import dump

FORMS={
  "latin_named":re.compile(r"\b(?:lat\.|latino|lat\.\s+tardo)\b",re.I),
  "derived_named":re.compile(r"\b(?:derivato|derivata|deriva|der\.|composto|comp\.)",re.I),
  "prefix_named":re.compile(r"\b(?:prefisso|pref\.)",re.I),
  "alternative":re.compile(r"\b(?:forse|probabilmente|incerto|variante)\b",re.I)
}
def norm(w):
    return "".join(c for c in unicodedata.normalize("NFD",w.casefold()) if not unicodedata.combining(c)).strip()
def read_one(q,cache):
    w=q["word"]; u="https://www.treccani.it/vocabolario/"+quote(w,safe="")+"/"
    p=cache/(sha256(u.encode()).hexdigest()+".html")
    now=time.monotonic()
    if p.exists():s=p.read_bytes()
    else:
        try:
            s=subprocess.run(["curl","-fsSL","--max-time","15","--retry","1","--max-filesize","3000000",u],
              capture_output=True,check=True).stdout
        except subprocess.CalledProcessError:
            return dict(q,url=u,status="official_exact_public_page_not_retrieved")
        p.write_bytes(s)
    tree=html.fromstring(s)
    canon=tree.xpath("//link[@rel='canonical']/@href")
    if not canon or norm(unquote(urlsplit(canon[0]).path).rstrip("/").split("/")[-1])!=norm(w):
        return dict(q,url=u,status="returned_page_not_exact_current_head")
    data=tree.xpath("//script[@id='__NEXT_DATA__']/text()")
    if not data:return dict(q,url=u,status="public_page_contains_no_vocabulary_body")
    body=json.loads(data[0])["props"].get("pageProps",{}).get("data",{})
    article=body.get("content")
    if not isinstance(article,str) or not article:return dict(q,url=u,status="public_page_contains_no_vocabulary_body")
    root=html.fragment_fromstring(article,create_parent="div")
    head=root.xpath(".//*[contains(concat(' ',normalize-space(@class),' '),' tc-title ')]")
    if len(head)!=1 or norm(head[0].text_content())!=norm(w):
        return dict(q,url=u,status="current_article_head_not_single_literal_target")
    paragraph=root.xpath("./p[position()<=4]");t=" ".join(" ".join(x.text_content().split()) for x in paragraph)
    delay=.7-(time.monotonic()-now)
    if delay>0:time.sleep(delay)
    return dict(q,url=u,canonical=canon[0],status="exact_current_publisher_article",article_sha256=sha256(s).hexdigest(),
      etymological_intro_sha256=sha256(t.encode()).hexdigest(),wording_flags={k:bool(v.search(t)) for k,v in FORMS.items()})
def run(w,cache,limit,tag):
    if tag and not re.fullmatch(r"[a-z0-9_-]+",tag):raise ValueError("invalid output tag")
    tag=("."+tag) if tag else ""
    r=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    raw=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=r["scope_sha256"]:raise ValueError("unmatched archive evidence")
    f=gzip.decompress((w/"raw-frequency-profiles-replayed.jsonl.gz").read_bytes())
    v=json.loads((w/"raw-frequency-replay-receipt.json").read_text())
    if sha256(f).hexdigest()!=v["replay_sha256"]:raise ValueError("frozen frequency prioritization changed")
    freq={r["word"]:max((z[2] for a in r["observations"] for z in a["exact_rows"]),default=0)
          for r in map(json.loads,f.splitlines()) if r["language"]=="it"}
    cat=defaultdict(list);n=Counter()
    for q in map(json.loads,raw.splitlines()):
        if q["language"]!="it" or q["authority"]!="exact_confirmed_archive_scope" or q["role"] not in {"member","representative"}:continue
        n["active_admitted_current_derivatives"]+=1
        if q["documented_model"]:n["already_verified_first_models"]+=1;continue
        cat[q["word"]].append([q["scope"],q["family"]])
    q=[dict(word=u,archive_routes=sorted(s),observed_spelling_IPM_routing_only=freq.get(u,0)) for u,s in cat.items()]
    q.sort(key=lambda v:(-v["observed_spelling_IPM_routing_only"],v["word"]))
    cache.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as e:
        a=list(e.map(lambda v:read_one(v,cache),q[:limit]))
    r=dict(publisher="https://www.treccani.it/vocabolario/",scope_inventory=dict(n),distinct_unbound_current_heads=len(q),
      priority_heads_attempted=len(a),outcomes=dict(Counter(x["status"] for x in a)),
      publisher_prose_redistributed=False,new_model_assignments=0,exact_frequency_assigned_by_article=False,
      output_sha256=dump(w/f"it-treccani-exact-priority-articles{tag}.jsonl.gz",a),production_changed=False)
    (w/f"it-treccani-exact-priority-articles{tag}-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for z in ("work","cache"):p.add_argument("--"+z,type=Path,required=True)
    p.add_argument("--limit",type=int,default=60);p.add_argument("--tag",default="")
    v=p.parse_args();run(v.work,v.cache,v.limit,v.tag)
