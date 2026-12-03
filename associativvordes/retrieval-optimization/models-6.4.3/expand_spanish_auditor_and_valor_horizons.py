"""Scan complete original Spanish source rows around the narrower model frontiers."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re,unicodedata as U
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from review_frequency_model_frontier import recalc
from span_marker import link_candidates
PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
SETUP={
 "val":dict(pattern=r"(?<!\w)(?:valor|valōrem|valorizar|valoración)(?!\w)",floor_scope="et11:membership:12386",
    pivot="stage643:model:val:es:latin-pivot:ualor",lexical_prefix="valor"),
 "aud":dict(pattern=r"(?<!\w)(?:auditor|auditorio|auditoría|auditōrium|auditorium|audītor|auditorius)(?!\w)",floor_scope="et11:membership:704",
    pivot="stage643:model:aud:es:latin-pivot:auditor",lexical_prefix="audit"),
}
def fold(w):return "".join(c for c in U.normalize("NFD",w.casefold()) if not U.combining(c))

def run(work,dataset,repo,base,member):
    if (digest(dataset),digest(base),digest(member))!=(PIN,BASE_LOCK,MEMBER_LOCK):raise ValueError("source archive changed")
    def d(n):
        return list(map(json.loads,gzip.decompress((work/n).read_bytes()).splitlines()))
    doc={x["scope"]:x for x in d("integrated-reviewed-bindings.jsonl.gz")}
    rows=defaultdict(dict);known={}; prior={}; exact_models={}
    with sql(base) as b,sql(member) as m:
        for f,c in SETUP.items():
            q="et11:element:"+f;fa="et11:family:"+f
            own={w for w, in b.execute("SELECT word FROM proposal WHERE query=? AND language='es'",(q,))}
            own|={w for w, in m.execute("SELECT word FROM added_search_pair WHERE query=? AND language='es'",(q,))}
            prior[f]=own
            known[f]={w:(i,role) for i,w,role in b.execute("SELECT id,word,role FROM archival_diagnostic WHERE family=? AND language='es'",(fa,))}
    for f,c in SETUP.items():c["regex"]=re.compile(c["pattern"],re.I)
    last=0
    with gzip.open(dataset,"rb") as fh:
        for last,l in enumerate(fh,1):
            low=l.lower()
            if b"valor" not in low and b"auditor" not in low:continue
            x=json.loads(l);title=x.get("word")
            if x.get("lang_code")!="es" or not title or x.get("pos") not in {"noun","verb","adj","adv"}:continue
            senses=[i for i,r in enumerate(x.get("senses",[])) if r.get("glosses") and not r.get("alt_of") and not r.get("form_of")]
            if not senses:continue
            t=x.get("etymology_text") or x.get("etymology_texts") or []
            t=" ".join(t) if isinstance(t,list) else t
            for f,c in SETUP.items():
                if not c["regex"].search(t):continue
                row=rows[f].setdefault(title,[])
                row.append(dict(raw_locus=[PIN,last,sha256(l).hexdigest()],pos=x["pos"],sense_slots=senses,
                    direct_lexical_connection_in_this_etymology=link_candidates(t,c["regex"]),
                    etymology_labels=sorted(set(c["regex"].findall(t)))))
    candidate={f:set(rows[f])|set(known[f])|{w for w in prior[f] if w.casefold().startswith(x["lexical_prefix"])}
        for f,x in SETUP.items()}
    keys={fold(w) for group in candidate.values() for w in group}; freq=defaultdict(lambda:defaultdict(list))
    sources={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if x["language"]=="es"}
    for sid in sources:
        for rank,row in json.loads((repo/"frequency lists"/sid).read_text()).items():
            for w,x in row.items():
                if fold(w) in keys:freq[fold(w)][sid].append((w,rank,x))
    result=[];counts=defaultdict(Counter)
    for f,c in SETUP.items():
        F=doc[c["floor_scope"]]["frequency_F"][0]
        for w in sorted(candidate[f]):
            sourceships=[]
            for sid in sorted(sources):
                v=freq[fold(w)][sid];list_exact=[q[2] for q in v if q[0]==w]
                hi=max(list_exact,default=None) if all(q[0]==w for q in v) else None
                sourceships.append(dict(source=sid,ipm=[0,hi]))
            bs,_=recalc(sourceships,sources)
            it=known[f].get(w)
            proof=doc.get(it[0],{}) if it else {}
            if it and it[1]=="base":state="confirmed_base_not_competitor"
            elif proof.get("documented_model") and proof.get("documented_model")!=c["pivot"]:state="already_proven_different_formation"
            elif proof.get("scope")==c["floor_scope"]:state="verified_lexical_ranking_anchor"
            elif bs[1]<F:state="research_spelling_upper_cannot_overtake"
            elif any(x["direct_lexical_connection_in_this_etymology"] for x in rows[f].get(w,[])):state="documentary_candidate_requiring_exact_membership_or_frequency"
            else:state="no_exact_approved_frequency_or_formation_yet"
            counts[f][state]+=1
            result.append(dict(root=f,word=w,linked_original_articles=rows[f].get(w,[]),source_spelling_bounds=sourceships,
              upper_F_not_lexical_allocation=bs[1],known_exact_membership_scope=it,analysis=state,
              saved_candidate=w in prior[f],final_selection=None))
    r=dict(original_spanish_dictionary_rows=last,output_sha256=dump(work/"es-documented-competitive-horizons.jsonl.gz",result),
           source_dictionary_sha256=PIN,focused_candidate_count=len(result),
           observed_scope_statuses={f:dict(v) for f,v in counts.items()},
           complete_global_model_inventories=0,production_changed=False)
    (work/"es-documented-competitive-horizons-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","dataset","repo","base","member"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.dataset,a.repo,a.base,a.member)
