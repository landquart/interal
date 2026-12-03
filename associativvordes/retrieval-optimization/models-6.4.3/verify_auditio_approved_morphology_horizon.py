"""Census the exact two-language auditio morphology lanes without asserting semantic completeness."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import bz2,gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql

GLEMM_SHA="192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40"
TERMS={"es":("esp","spa",{"audición","audicionar"}),"it":("ita","ita",{"audizione","radioaudizione"})}
def run(w,base,member,glemm,morph,lock):
    if (digest(base),digest(member),digest(glemm))!=(BASE_LOCK,MEMBER_LOCK,GLEMM_SHA):
        raise ValueError("working archive or raw morphology differs")
    cfg=json.loads(lock.read_text())["source_locks"]
    prior=json.loads((w/"localized-auditio-model-horizon-receipt.json").read_text())
    a=gzip.decompress((w/"localized-auditio-model-horizon.jsonl.gz").read_bytes())
    if sha256(a).hexdigest()!=prior["output_sha256"]:raise ValueError("incorrect localized finite candidate census")
    old={(q["language"],q["word"]) for f in a.splitlines() if (q:=json.loads(f))}
    routes={};out=[]
    with ZipFile(glemm) as z:
        for l,(gl,mo,names) in TERMS.items():
            r=defaultdict(list);counts=Counter()
            for section in ("defs","pairs"):
                file=f"GLeMM/{gl}/{section}.tsv.bz2"
                data=z.read(file); h=sha256(data).hexdigest()
                for i,s in enumerate(bz2.decompress(data).splitlines(),1):
                    t=s.decode("utf8").split("\t");counts[section]+=1
                    if len(t)<4 or i==1:continue
                    if t[0] not in names and t[2] not in names:continue
                    word=t[0] if t[2] in names else t[2]
                    if word in names:continue
                    reason="contains_exact_anchor_under_historical_def_gloss_channel" if section=="defs" else "only_formal_search_route"
                    r[word].append([section,h,i,sha256(s).hexdigest(),t[0],t[1],t[2],t[3],reason])
            q=morph/(mo+".tsv")
            if digest(q)!=cfg[l]["sha256"]:raise ValueError("different official MorphyNet release")
            for i,s in enumerate(q.open("rb"),1):
                t=s.decode("utf8").rstrip("\r\n").split("\t");counts["morphynet"]+=1
                if len(t)!=6 or t[0]==t[1] or t[-1] not in {"suffix","prefix"}:continue
                if t[0] not in names and t[1] not in names:continue
                word=t[0] if t[1] in names else t[1]
                if word in names:continue
                r[word].append(["morphynet",cfg[l]["sha256"],i,sha256(s).hexdigest(),*t])
            routes[l]=dict(binary_source_pins_verified=True,row_counts=dict(counts),proposed_words=len(r),
                           source_proposed_words_outside_prior_finite_set=sum((l,v) not in old for v in r))
            for word,loci in sorted(r.items()):
                out.append(dict(word=word,language=l,already_in_original_finite_horizon=(l,word) in old,
                                mechanism_specific_loci=loci,model_proven_by_gloss_alone=False,
                                new_membership_approved=False,final_representative=None))
    documented_other_lanes={
      ("es","auditivamente"):("https://dle.rae.es/auditivo",
         "The adverb is formed from auditivo; the adjective follows a different historical suffix route from the substantive auditio."),
      ("it","radioauditore"):("https://www.treccani.it/vocabolario/radioauditore/",
         "Treccani gives radio + auditore, formed on the example of radioaudizione. Analogy is not a lexical donor in that path.")
    }
    for item in out:
        k=item["language"],item["word"]
        if k in documented_other_lanes:
            ref,why=documented_other_lanes[k]
            item.update(research_assessment="different_first_model_not_current_action_branch",evidence=ref,scope_rationale=why)
    rep=dict(by_language=routes,documented_other_historical_branches=sum("research_assessment" in x for x in out),new_wordforms_not_previously_seen=sum(not x["already_in_original_finite_horizon"] for x in out),
        source_routes_not_complete_lexical_inventory=True,globally_certified_models=0,production_changed=False,
        output_sha256=dump(w/"auditio-approved-morphology-horizon.jsonl.gz",out))
    (w/"auditio-approved-morphology-horizon-receipt.json").write_text(json.dumps(rep,indent=2,sort_keys=True)+"\n")
    print(rep,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","glemm","morph","lock"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.glemm,a.morph,a.lock)
