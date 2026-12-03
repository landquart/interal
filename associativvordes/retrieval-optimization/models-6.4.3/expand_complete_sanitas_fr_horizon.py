"""A full-source outer search for independent candidates of the French sanitas model."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re
import unicodedata as U
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from review_frequency_model_frontier import recalc

NATIVE_PIN="33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c"
P=r"(?<!\w)(?:santé|sanité|sānĭtās|sanitas|sanitatem|sanitaire|sanitariser)(?!\w)"
PAT=re.compile(P,re.I)
EXQ="et11:element:san"
FAMILY="et11:family:san"

def fold(w):
    return "".join(c for c in U.normalize("NFD",w.casefold()) if not U.combining(c))

def run(work,base,member,repo,source):
    if (digest(base),digest(member),digest(source))!=(BASE_LOCK,MEMBER_LOCK,NATIVE_PIN):
        raise ValueError("input sources non-reproducible")
    with sql(base) as db,sql(member) as m:
        prior={w for w, in db.execute("SELECT word FROM proposal WHERE query=? AND language='fr'",(EXQ,))}
        new={w for w, in m.execute("SELECT word FROM added_search_pair WHERE query=? AND language='fr'",(EXQ,))}
        catalog={w:(i,role) for i,w,role in db.execute("SELECT id,word,role FROM archival_diagnostic WHERE family=? AND language='fr'",(FAMILY,))}
        spelling={w:json.loads(p) for w,p in db.execute("SELECT word,payload FROM spelling_frequency WHERE language='fr' AND mode='exact'")}
    full=defaultdict(list);a=0; French=0
    with gzip.open(source,"rb") as f:
        for a,r in enumerate(f,1):
            body=r.lower()
            if b"sanit" not in body and b"sant" not in body:continue
            q=json.loads(r)
            if q.get("lang_code")!="fr" or not q.get("word"):continue
            French+=1
            tx=q.get("etymology_text") or q.get("etymology_texts") or []
            tx=tx if isinstance(tx,str) else " ".join(tx)
            hits=sorted(set(x.casefold() for x in PAT.findall(tx)))
            if not hits:continue
            sc=[i for i,s in enumerate(q.get("senses",())) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if q.get("pos") not in {"noun","adj","adv","verb"} or not sc:continue
            full[q["word"]].append(dict(scope_slots=sc,pos=q["pos"],matched_exact_historical_terms=hits,
                locus=[NATIVE_PIN,a,sha256(r).hexdigest()],historical_context=tx))
    print("Native FR rows",a,"broad prefilter",French,"word queries by literal etymology",len(full),flush=True)
    native_hits=len(full)
    candidates=set(full)|set(catalog)|{w for w in prior|new if re.fullmatch(r"(santé|sanité|sanitas|sanitaire|sanitaris\w*)(?:\s+.+)?",w,re.I)}
    source_configs={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if r["language"]=="fr"}
    wkeys={fold(w) for w in candidates}
    total=defaultdict(lambda:defaultdict(list))
    for sid in source_configs:
        x=json.loads((repo/"frequency lists"/sid).read_text())
        for k,v in x.items():
            for term,ipm in v.items():
                w=fold(term)
                if w in wkeys:total[w][sid].append([term,k,ipm])
    out=[]
    floor=next(r["F"][0] for r in map(json.loads,gzip.decompress((work/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz").read_bytes()).splitlines()) if r["word"]=="santé")
    for w in sorted(candidates):
        v=total[fold(w)];src=[];ext=[]
        for s in sorted(source_configs):
            obs=v[s];exact=[x for x in obs if x[0]==w]
            h=max((x[-1] for x in exact),default=None)
            if any(r[0]!=w for r in obs):h=None
            src.append(dict(source=s,ipm=[0,h]))
            ext.extend([s,*z] for z in obs)
        fixed,_=recalc(src,source_configs)
        state="ceiling_below_sante_verified_lower" if fixed[1]<floor else "not_numerically_excluded_before_model_review"
        if w=="santé":state="verified_sante_scope_anchor"
        out.append(dict(word=w,linked_original_citations=full[w],archive_membership=catalog.get(w),
             old_search_result=w in prior,new_search_result=w in new,source_literal_bounds=src,spelling_hits=ext,
             F_upper_research_only=fixed[1],safe_frequency_state=state,new_membership_or_model_promoted=False))
    r=dict(full_original_french_edition_pin=NATIVE_PIN,complete_source_rows=a,
       initial_plus_added_proposal_words=len(prior|new),exact_text_trace_headwords=native_hits,candidate_headwords=len(out),
       candidate_coverage_not_certified="This is a one-source exact ancestry-string lane plus earlier candidate lists, not an exhaustive historical paraphrase proof.",
       verified_sante_F_lower=floor,numeric_lane_counts=dict(Counter(x["safe_frequency_state"] for x in out)),
       all_candidate_profiles_sha256=dump(work/"sanitas-fr-outer-horizon-profiles.jsonl.gz",out),
       final_representative=None,production_changed=False)
    (work/"sanitas-fr-outer-horizon-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","repo","source"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.repo,a.source)
