"""Probe derivational paths with MorphyNet, without promoting synchronic edges to etymology."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql

MAP={"eng":"en","deu":"de","fra":"fr","ita":"it","rus":"ru","spa":"es"}
POS={"N":"noun","V":"verb","J":"adj","A":"adj","R":"adv"}
ELIGIBLE={"owner_accepted","prior_owner_working_scope","exact_confirmed_archive_scope"}

def run(work,member,lock,raw):
    if digest(member)!=MEMBER_LOCK:raise ValueError("original scope archive changed")
    proof=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    x=gzip.decompress((work/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(x).hexdigest()!=proof["scope_sha256"]:raise ValueError("integrated snapshot differs")
    rows=list(map(json.loads,x.splitlines()))
    with sql(member) as db:
        pos={i:p for i,p in db.execute("SELECT id,pos FROM archive_evidence WHERE archive_status='confirmed'")}
    by=defaultdict(list);modelled=defaultdict(list)
    for r in rows:
        p=pos.get(r["scope"].rsplit(":",1)[-1])
        if p not in POS.values() or not r["family"] or r["authority"] not in ELIGIBLE:continue
        k=(r["language"],r["word"],p)
        by[k].append(r)
        if r["documented_model"] and r["role"]!="base":modelled[k].append(r)

    all_edges=[];triage=[];counts=Counter();source_locks={}
    for source in json.loads(lock.read_text())["artifacts"]:
        if source["resource"]!="derivation" or source["language"] not in MAP:continue
        code=source["language"];l=MAP[code];path=raw/(code+".tsv")
        if (path.stat().st_size,digest(path))!=(source["bytes"],source["sha256"]):
            raise ValueError("incorrect derivational-source version")
        source_locks[l]={"sha256":source["sha256"],"url":source["url"],"license":source["license"]}
        with path.open("rb") as fh:
            for n,b in enumerate(fh,1):
                t=b.decode("utf8").rstrip("\r\n").split("\t")
                if len(t)!=6:
                    counts[l,"malformed_rows_ignored"]+=1;continue
                src,dest,sp,dp,morph,kind=t
                counts[l,"rows_checked"]+=1
                if src==dest or kind not in {"prefix","suffix"} or POS.get(sp) is None or POS.get(dp) is None:continue
                A=by.get((l,src,POS[sp]),[]);B=by.get((l,dest,POS[dp]),[])
                if not A or not B:continue
                rv=[(a,b) for a in A for b in B if a["family"]==b["family"]]
                for a,p in rv:
                    if a["scope"]==p["scope"]:continue
                    if len(A)!=1 or len(B)!=1:
                        state="ambiguous_lexeme_or_family_requires_original_article"
                    elif not a["documented_model"]:
                        state="no_independently_documented_first_model_at_source"
                    elif p["documented_model"] is None:
                        state="investigate_serial_derivation_original_lexical_labels"
                    elif p["documented_model"]==a["documented_model"]:
                        state="known_documentary_model_has_morphology_corroboration"
                    else:
                        state="synchronic_relation_not_equivalent_to_historical_first_model"
                    counts[l,state]+=1
                    r=dict(language=l,a=[a["scope"],src,POS[sp],a["documented_model"]],
                      b=[p["scope"],dest,POS[dp],p["documented_model"]],family=a["family"],
                      loc=[source["sha256"],n,sha256(b).hexdigest()],added_layer=[kind,morph],status=state,
                      valid_historical_model_promoted=False)
                    all_edges.append(r)
                    if state.startswith(("investigate_","known_documentary_","synchronic_relation_")):triage.append(r)
    result=dict(per_language=[[l,s,n] for (l,s),n in sorted(counts.items())],source_locks=source_locks,
        same_family_bound_word_and_pos_pairs=len(all_edges),relevant_scoped_relations=len(triage),
        scoped_relations_sha256=dump(work/"morphynet-model-continuity-focused.jsonl.gz",triage),
        full_audit_sha256=dump(work/"morphynet-model-continuity-all.jsonl.gz",all_edges),
        same_source_ancestry_caution="MorphyNet derives from Wiktionary. It is a separately processed morphological check, not independent etymological proof.",
        published_memberships_changed=0,production_changed=False)
    (work/"morphynet-model-continuity-receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in result.items() if k!="source_locks"},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member","lock","raw"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lock,a.raw)
