"""Apply narrowly reviewed historical first-formation pivots to exact native readings.

The normalization manifest names attested intermediate lexemes and their exact
parent edges, not string endings. Later descendants can share the pivot only
when every intervening explicit dictionary edge was reverified.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import latin,LS_URL

# The identity of a language-local model includes family and pivot, not suffix
# alone. These are explicit historical formations, not word-pattern rules.
RULES={
 ("ocul","ocularis","oculus"):("-aris","ocularis is the relational adjective formed on oculus; loan transport does not form a new local suffix."),
 ("fin","finalis","finis"):("-alis","Finalis is directly from finis. When finalitas continues finalis, the later abstract ending is not a first-step model."),
 ("aud","audientia","audio"):("-entia","Audientia is the action/ability noun via present participle audiens. The verbal stem vowel and participial inflection are not separately meaningful models."),
 ("aud","auditio","audio"):("-tio","Auditio is a documented hearing action noun from audio. Its theme vowel is not part of the independent root aud-."),
 ("aud","auditor","audio"):("-tor","Auditor is the agent noun from audio. The theme i is not part of the independent root aud-. The auditorius adjective requires a separate competing analyses check."),
 ("nasc","nativus","nascor"):("-ivus","Nativus uses the inherited natus base, an inflectional participle. Nativity continues nativus; its nominalizer is later."),
 ("nasc","natura","nascor"):("-tura","Natura is the independent formation of the future-participial/nominal branch, distinct from nativus; this does not classify French naître as a derivative."),
 ("cred","credibilis","credo"):("-bilis","Credibilis is the ability/possibility adjective from credo; retain the historically identified base, not an arbitrary final syllable."),
 ("val","validus","valeo"):("-idus","Validus derives from valeo. Validitas continues validus and hence shares the earliest adjective formation."),
 ("val","valor","valeo"):("-or","Valor is a distinct first-step noun recorded under the valeo line, not a later derivative of validus."),
 ("san","sanitas","sanus"):("-itas","Sanitas is the abstract noun from sanus. A later French suffix on sanitaire is later than the documented sanitas source."),
 ("tempor","temporarius","tempus"):("-arius","Temporarius is the relational adjective from the tempor- oblique stem of tempus; the oblique stem is inflectional."),
 ("simil","similitudo","similis"):("-tudo","Similitudo is abstract nominalization of similis; the connective vowel does not constitute a distinct independent formation."),
 ("cur","curiosus","cura"):("-osus","Curiosus derives from noun cura with the quality suffix, not from the modern English adjective or verb."),
 ("voc","uocalis","uox"):("-alis","Vocalis is the relational adjective on vox/voc-. The earlier recorded vox/voco relationship is not taken as a derivational model for the lexical base vox."),
 ("civ","ciuicus","ciuis"):("-icus","Civicus is a relational adjective directly formed from civis, distinct from the abstract civitas route."),
 ("ferr","ferreus","ferrum"):("-eus","Ferreus denotes material and is formed directly from ferrum. It does not use the later French/English ending as an independent first model."),
 ("nav","naualis","nauis"):("-alis","Navalis is independently attested from navis, not an apparent ending-based derivative of the English noun."),
 ("form","formalis","forma"):("-alis","Formalis is the documented relational adjective on forma, distinct from the action-noun route via formo."),
 ("neg","negatio","nego"):("-atio","Negatio is the Latin action noun from nego; modern native reanalysis through a borrowed verb is not the earlier first model."),
 ("port","portabilis","porto"):("-bilis","Portabilis is independently derived from porto. Its verbal theme vowel is not a separate component."),
 ("pugn","pugnax","pugno"):("-ax","Pugnax is the first adjective on pugno; pugnacitas is a later nominal derivative."),
 ("mor","mortalis","mors"):("-alis","Mortalis is the adjective from the mort- inflectional stem of mors, not a derivative of the modern local spelling."),
}
# Cases with an independently supported competing first derivational history.
HOLD={"et11:membership:664":"Auditorius from auditor is documented by Lewis & Short, but the exact native source treats -torius as direct; do not merge without resolving this reading."}

def normalize_rule(k):
    f,child,parent=k
    return f,latin(child),latin(parent)

def candidates(row,rules):
    if row["status"]!="independent_directed_classical_chain_on_exact_native_scope":return []
    family=row["family"].split(":")[-1]
    if row["archive_id"] in HOLD:return []
    chain=row["classical_chain"]; found={}
    for j,(a,b) in enumerate(zip(chain,chain[1:])):
        parent=latin(b["word"]);child=latin(a["word"])
        if not a["stated_parent_keys"] or a["stated_parent_keys"][0]!=parent:
            raise ValueError("no directed explicit documentary etymon")
        k=(family,child,parent)
        if k in rules:
            component,reason=rules[k]
            found[(child,parent)]=dict(component=component,explanation=reason,edge_index=j,
                 historical_child=a["word"],historical_parent=b["word"],child_entry=a["entry"],parent_entry=b["entry"])
    return list(found.values())

def run(work):
    r=json.loads((work/"classical-model-route-receipt.json").read_text())
    raw=gzip.decompress((work/"classical-exact-model-route-evidence.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=r["exact_route_sha256"]:raise ValueError("exact chain bytes changed")
    rules={normalize_rule(k):v for k,v in RULES.items()}
    result=[];review=[];combined=Counter()
    for a in map(json.loads,raw.splitlines()):
        m=candidates(a,rules)
        i=a["archive_id"]
        if len(m)!=1:
            if i in HOLD:
                review.append(dict(archive_id=i,word=a["word"],reason=HOLD[i],model_assigned=False))
            continue
        q=m[0];l=a["language"];f=a["family"];pivot=latin(q["historical_child"])
        identity=f"stage643:model:{f.split(':')[-1]}:{l}:latin-pivot:{pivot}"
        combined[f,l,identity]+=1
        result.append({k:a[k] for k in ("archive_id","archive_model_id","family","language","word","lexeme","sense","native_locus")}|
            dict(first_component=q["component"],stable_model=identity,historical_pivot=q,reference=LS_URL,
                 consideration="documentary_exact_archival_model_only_not_membership_authorization",
                 approved_lexeme_frequency=None,model_pool_closed=False,representative=None))
    receipt={"first_component_scopes":len(result),"active_reviewed_classical_model_keys":len(combined),
       "cohort_by_language":dict(Counter(x["language"] for x in result)),
       "multi_scope_documentary_keys":sum(x>1 for x in combined.values()),"held_cases":review,
       "source_exact_routes_sha256":r["exact_route_sha256"],
       "output_sha256":dump(work/"certified-classical-first-formations.jsonl.gz",result),
       "production_changed":False,"final_representatives":0}
    (work/"certified-classical-first-formations-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(receipt,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)
