"""Trace first documentary cues from public ATILF/TLFi lexical articles, not licensed bulk XML."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote,unquote,urlsplit
import gzip,json,re,subprocess,time
from lxml import html
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql

PAT={
 "direct_derivation":re.compile(r"\b(?:d[ée]r(?:iv[ée]e?)?\.|d[ée]riv[ée]e?|form[ée]e?)\s+(?:de|du|d[’'])",re.I),
 "explicit_suffix":re.compile(r"\bsuff(?:\.|ixe)",re.I),
 "explicit_prefix":re.compile(r"\bpr[ée]f(?:\.|ixe)",re.I),
 "borrowing":re.compile(r"\b(?:empr\.|emprunt[ée]e?|issu[e]?)\b",re.I),
 "competing_routes":re.compile(r"\b(?:peut-être|probablement|paraît|semble|alternative|hypothèse)\b",re.I)}
POS={"noun":"nom","verb":"verbe","adj":"adjectif","adv":"adverbe"}
def get(q,cache):
    # The service publishes separate lexical readings. Select the exact current
    # orthography and available POS, and grant no automatic identity.
    word=q["word"]; desired=q["requested_pos"]
    url=f"https://www.cnrtl.fr/etymologie/{quote(word,safe='')}/{desired}"
    key=cache/(sha256(url.encode()).hexdigest()+".html")
    start=time.monotonic()
    if key.exists():raw=key.read_bytes()
    else:
        try:raw=subprocess.run(["curl","-fsSL","--max-time","15","--retry","1","--max-filesize","2500000",url],
                                 capture_output=True,check=True).stdout
        except subprocess.CalledProcessError:return dict(q,url=url,status="public_exact_route_not_retrieved")
        key.write_bytes(raw)
    doc=html.fromstring(raw)
    c=doc.xpath("//link[@rel='canonical']/@href")
    path=unquote(urlsplit(c[0]).path).split("/") if c else []
    roles=[x for x in path[3:] if x]
    if not path or len(path)<3 or path[2]!=word or not any(re.fullmatch(re.escape(desired)+r"\d*",x) for x in roles):
        return dict(q,url=url,status="no_exact_current_spelling_and_POS_returned")
    out=[]
    for e in doc.xpath("//*[contains(concat(' ', normalize-space(@class), ' '), ' s-etymology ')]"):
        t=" ".join(e.text_content().split())
        if not t:continue
        out.append(dict(text_sha256=sha256(t.encode()).hexdigest(),wording_flags={k:bool(r.search(t)) for k,r in PAT.items()}))
    delay=.7-(time.monotonic()-start)
    if delay>0:time.sleep(delay)
    return dict(q,url=url,canonical=c[0],status="exact_head_and_POS_one_history" if len(out)==1 else
      "multiple_or_missing_histories",article_sha256=sha256(raw).hexdigest(),history_observation_slots=out)

def run(w,mem,cache,limit,tag=""):
    if tag and not re.fullmatch(r"[a-z0-9_-]+",tag):raise ValueError("invalid output tag")
    tag=("."+tag) if tag else ""
    if digest(mem)!=MEMBER_LOCK:raise ValueError("owner decision baseline altered")
    a=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    rep=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(a).hexdigest()!=rep["scope_sha256"]:raise ValueError("archive digest changed")
    forms=gzip.decompress((w/"raw-frequency-profiles-replayed.jsonl.gz").read_bytes())
    prior=json.loads((w/"raw-frequency-replay-receipt.json").read_text())
    if sha256(forms).hexdigest()!=prior["replay_sha256"]:raise ValueError("frequency baseline changed")
    freq={r["word"]:max((z[2] for x in r["observations"] for z in x["exact_rows"]),default=0)
          for r in map(json.loads,forms.splitlines()) if r["language"]=="fr"}
    with sql(mem) as d:
        pos={i:p for i,p in d.execute("SELECT id,pos FROM archive_evidence WHERE archive_status='confirmed'")}
    exact=defaultdict(list);states=Counter()
    for q in map(json.loads,a.splitlines()):
        if (q["language"],q["authority"])!=("fr","exact_confirmed_archive_scope") or q["role"] not in {"member","representative"}:continue
        states["active_archive_scopes"]+=1
        if q["documented_model"]:states["already_proven"]+=1;continue
        p=POS.get(pos.get(q["scope"].split(":")[-1]))
        if not p:states["unbound_without_supported_POS"]+=1;continue
        exact[q["word"],p].append([q["scope"],q["family"]])
    cache.mkdir(parents=True,exist_ok=True);out=[]
    for (wrd,p),scopes in sorted(exact.items(),key=lambda kv:(-freq.get(kv[0][0],0),kv[0])):
        out.append(dict(word=wrd,requested_pos=p,exact_archive_scopes=scopes,
                        top_observed_spelling_IPM_routing_priority_only=freq.get(wrd)))
    with ThreadPoolExecutor(max_workers=2) as e:
        a=list(e.map(lambda q:get(q,cache),out[:limit]))
    r=dict(official_source="https://www.atilf.fr/ressources/tlfi/",scope_readiness=dict(states),
       exact_archive_word_POS_routes=len(out),retrieval_outcomes=dict(Counter(q["status"] for q in a)),
       attempted_priority_routes=len(a),direct_model_edges_assigned=0,actual_IPM_assigned=0,production_changed=False,
       no_article_prose_redistributed=True,output_sha256=dump(w/f"fr-tlfi-priority-documentary-routes{tag}.jsonl.gz",a))
    (w/f"fr-tlfi-priority-documentary-routes{tag}-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member","cache"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--limit",type=int,default=60)
    p.add_argument("--tag",default="")
    a=p.parse_args();run(a.work,a.member,a.cache,a.limit,a.tag)
