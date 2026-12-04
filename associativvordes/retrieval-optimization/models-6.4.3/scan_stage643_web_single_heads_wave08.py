"""One exact dictionary scan per edition for currently frequency-ready web routes."""
from argparse import ArgumentParser
import gzip,json
from hashlib import sha256
from pathlib import Path
from verify_stage643_altercation_floor import scans
from load_stage643_reviewed_model_batches import APPROVED
from audit_stage643_short_latin_lookup import lines

ATLAS="365ef0a06ca8444e62a34228529cbb99f2d2faca49903cc36231a2706910ced5"

def run(work,atlas,en,it,it_native,out):
    raw=gzip.decompress(atlas.read_bytes())
    if sha256(raw).hexdigest()!=ATLAS:
        raise ValueError("unapproved scope intake")
    pinned={}
    for path in work.glob("stage643-*.json"):
        content=path.read_bytes()
        pin=sha256(content).hexdigest()
        if pin not in APPROVED:
            continue
        p=json.loads(content)
        for q in p["records"]:
            k=q["scope"]
            if k in pinned or k not in APPROVED[pin] or not q["development_only"]:
                raise ValueError("overlapping or unauthorized source evidence")
            pinned[k]=(q,path.name,pin)
    candidates={}
    for r in map(json.loads,raw.splitlines()):
        sid=r["source"]
        if sid not in {"en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json",
                       "it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json"}:
            continue
        for w in r["word_queries"]:
            for f in w["recipient_scopes"]:
                if not f["sole_pending_frequency_scope"] or f["scope"] not in pinned:
                    continue
                q,name,pin=pinned[f["scope"]]
                if (q["word"],q["language"],q["old_model"])!=(w["word"],w["language"],f["archive_model"]) or [q["documented_model"]]!=f["model_keys"]:
                    continue
                candidates[f["scope"]]=(sid,f,q,name,pin)
    ws={la:{q["word"].casefold() for _,_,q,_,_ in candidates.values() if q["language"]==la} for la in ("en","it")}
    indexed={e:scans(path,e,ws[e.split("-")[0]]) for e,path in (("en",en),("it",it),("it-native",it_native))}
    eligible=[]
    for i,(sid,f,q,name,d) in sorted(candidates.items()):
        la,w=q["language"],q["word"];ref=q["source"]
        heads=[]; edition_names=["en"] if la=="en" else ["it","it-native"]
        for e in edition_names:
            h=indexed[e][w.casefold()]
            if len(h)!=1 or h[0]["spelling"]!=w or len(h[0]["slots"])!=1:
                break
            heads.append({"edition":e,**h[0]})
        if len(heads)!=len(edition_names) or len({h["pos"] for h in heads})!=1:
            continue
        matches=lambda h: h["line"]==ref.get("line") and h["sha256"]==ref.get("raw_sha256") and (h["slots"][0][0],h["slots"][0][1])==(ref.get("slot"),[q["gloss"]])
        if not any(map(matches,heads)):
            continue
        eligible.append(dict(scope=i,word=w,language=la,pos=heads[0]["pos"],gloss=q["gloss"],source=sid,model_packet=name,digest=d,
           lemma_spelling_hint=f["frozen_aggregate_spelling_ipm_hint"],head_slots=[{k:h[k] for k in ("edition","line","sha256","pos","slots")} for h in heads],
           still_requires_editorial_review=True,frequency_allocated=False))
    result=dict(input_scopes=len(candidates),unique_names={k:len(v) for k,v in ws.items()},qualified_editorial_check=len(eligible),results=eligible,
       automatic_allocations=0,production_changed=False,protected_scores_accessed=False)
    out.write_text(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="results"},sort_keys=True))
    for q in eligible:print(q["scope"],q["word"],q["pos"],q["lemma_spelling_hint"],q["model_packet"])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","atlas","en","it","it-native","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
