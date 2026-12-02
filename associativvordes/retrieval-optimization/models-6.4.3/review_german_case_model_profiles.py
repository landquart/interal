"""Bind restored German corpus capitalization only to independently reviewed lexemes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import gzip
import json
from pathlib import Path
from inventory_model_frequency_scopes import sql,dump
from review_frequency_model_frontier import recalc
from replay_raw_ipm_sources import same
from model_frequency_proof_gate import select
from recover_dlex_tagged_lemma_frequency import SID

DOC={
  "1563":("aktiv","-iv","https://www.duden.de/rechtschreibung/aktiv","Latin activus from actum of agere establishes the first significant adjective component -ivus."),
  "1564":("Aktivität","-iv","https://www.duden.de/rechtschreibung/Aktivitaet","Latin activitas carries the activ- adjective first; French transmission and abstract -ität do not introduce a separate first model."),
  "1565":("aktivieren","-iv","https://www.duden.de/rechtschreibung/aktivieren","Duden traces French activer through actif to Latin activus. -ieren belongs to the later verb layer."),
  "1568":("Aktivierung","-iv","https://www.duden.de/rechtschreibung/Aktivierung","The exact action noun follows the verb aktivieren; the action suffix -ung is later than the inherited adjective formation."),
  "3042":("Körperschaft","-schaft","https://www.zdl.org/wb/wortgeschichten/K%C3%B6rperschaft","The documented collective meaning built on Körper takes first -schaft. Keep Körperschaftssteuer evidence as a later compound until its separate membership is granted."),
}
MODEL={"ag":"stage643:model:ag:de:iv","corp":"stage643:model:corp:de:collective-schaft"}

def run(work,base,repo):
    w=work/"dlex-v2";pin=json.loads((w/"dlex-tagged-lemma-pos-receipt.json").read_text())
    data=gzip.decompress((w/"dlex-tagged-lemma-pos-scopes.jsonl.gz").read_bytes())
    if sha256(data).hexdigest()!=pin["sha256"] or pin["release_version"]!=2:raise ValueError("bad source typed table")
    cfg={p["id"]:p for p in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    result=[];rows=defaultdict(list)
    with sql(base) as d:
        for a in map(json.loads,data.splitlines()):
            i=a["archive_id"]
            if i not in DOC:continue
            if not a["raw_counts_match_lemma_total"] or not a["source_locators"] or a["condition"]!="verified_exact_case_lemma_all_counts_in_requested_pos":
                raise ValueError("case restoration not trustworthy for proof")
            word,first,source,reason=DOC[i]
            f=a["family"].split(":")[-1];m=MODEL[f]
            if word!=a["word"]:raise ValueError("archive noun/verb changed")
            (q,)=d.execute("SELECT payload FROM spelling_frequency WHERE language='de' AND word=? AND mode='exact'",(word,)).fetchone()
            p=json.loads(q);obs=[];val=float(a["raw_selected_pos_ipm"])
            for o in p["observations"]:
                src=o["source"];lo=0;hi=o["upper_IPM"]
                if any(j["match"]!="exact" for j in o["hits"]):hi=None
                if src==SID:
                    if not any(r["spelling"].lower()==word.lower() and r["ipm"]+1e-6>=val for r in o["hits"]):
                        raise ValueError("observed exact original data exceeds the locked spelling aggregate")
                    lo=hi=val
                obs.append({"source":src,"ipm":[lo,hi]})
            F,I=recalc(obs,cfg)
            r={"scope":"et11:membership:"+i,"lexeme":a["lexeme_id"],"sense":a["sense_id"],"family":a["family"],
               "word":word,"language":"de","model":m,"first_component":first,"reference":source,"case_lexical_reason":reason,
               "raw_dlex_pos_loci":a["source_locators"],"ipm_by_source":obs,"F":F,"weighted_ipm":I,
               "frequency_is_for_one_lexeme_not_one_sense":True,"representative":None}
            result.append(r)
            rows[m].append({**r,"first_component_proven":True,"confirmed_membership":True,"exact_lexeme_frequency":True,"excluded":False})
    if len(result)!=len(DOC):raise ValueError("a previously bound source profile was lost")
    view={}
    for k,r in rows.items():
        partial=select(k,r,False)
        view[k]={"observed_potential_leaders":[x["word"] for x in r if x["lexeme"] in partial["possible_lexemes"]],
                  "observed_dominated":[x["word"] for x in r if x["lexeme"] not in partial["possible_lexemes"]],
                  "final_representative":None,"blocked_by_open_inventory":True}
    rec={"exact_lexical_allocations":len(result),"model_pool_observations":view,
        "regeln":"-en ending alone is not an independently proven derivation; model assignment remains separate.",
        "sha256":dump(work/"german-exact-case-model-profiles-5.jsonl.gz",result),"production_changed":False}
    (work/"german-exact-case-model-receipt.json").write_text(json.dumps(rec,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(rec)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo)
