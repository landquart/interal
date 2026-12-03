"""Find unindexed Latin cross-reference hints in first headword metadata, not senses."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from html import unescape
import json,re
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin,WN,stated_parents

XMLKEY=re.compile(rb'\bkey="([^"]+)"')
SUFFIX=re.compile(rb'<sense\b[^>]*>\s*<hi(?:\s[^>]*)?>\s*(?:f|m|n)\.?\s*</hi>\s*\[([^<\]\[\n]+)\]\s*\.?\s*</sense>')
LABEL="stage643-lewis-short-unindexed-header-parent-hints"
TRIAGE="stage643-earliest-formation-blocker-source-triage"

def load_hints(path):
    if digest(path)!=LS_PIN:raise ValueError("unapproved Latin source")
    terms=defaultdict(list);guess=[]
    for e in E.finditer(path.read_bytes()):
        b=e[0];h=H.search(b)
        if h is None:continue
        word=unescape(h[1].decode());key=latin(word)
        if not WN.fullmatch(key):
            spelling=XMLKEY.search(b[:b.index(b">")+1])
            joined=key.replace("-","")
            if spelling is None or "-" not in key or not WN.fullmatch(joined) or latin(unescape(spelling[1].decode()))!=joined:
                continue
            key=joined
        loc=[e[1].decode(),sha256(b).hexdigest()]
        terms[key].append(loc)
        i=b.find(b"<sense",h.end())
        if i<0 or b"<etym" in b[:i]:continue
        note=SUFFIX.match(b,i)
        if not note:continue
        cues=stated_parents(unescape(note[1].decode()))
        if len(cues)!=1 or cues[0]==key:continue
        guess.append((key,cues[0],word,loc))
    return {(k,par):dict(child_title=w,child_locus=loc,possible_parent_key=par,possible_parent_locus=terms[par][0])
            for k,par,w,loc in guess if len(terms[k])==len(terms[par])==1}

def run(w,native,lewis):
    refs=load_hints(lewis)
    by_title=defaultdict(list)
    for (title,p),q in refs.items():by_title[title].append(q)
    triage={x["scope"]:g for g in locked(w,TRIAGE+".jsonl.gz",TRIAGE+"-receipt.json","output_sha256") for x in g["pending_development_readings"]}
    records=[]
    for x in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256"):
        i=x["archive_id"]
        if i not in triage or not x["latin_mention_sequence"]:continue
        g=triage[i]
        h=x["latin_mention_sequence"][0]["key"]
        for q in sorted(by_title[h],key=lambda y:y["possible_parent_key"]):
            if (x["language"],x["family"])!=(g["language"],g["family"]) or x["model_assigned"] or x["membership_changed"]:
                raise ValueError("signed working source scope changed")
            records.append(dict(native_scope=i,archive_group=g["archival_group"],family=g["family"],language=g["language"],word=x["word"],
                 locator=x["native_locus"],hint=q,requires_independent_role_and_sense_validation=True))
    records.sort(key=lambda r:(r["language"],r["family"],r["word"],r["native_scope"]))
    rc=dict(source=LS_URL,source_sha256=LS_PIN,unambiguous_single_headword_bracket_hints_total=len(refs),
       archived_development_readings_with_such_hint=len({x["native_scope"] for x in records}),
       working_groups_with_hint=len({x["archive_group"] for x in records}),
       by_language=dict(Counter(x["language"] for x in records)),candidate_hints_only=True,assigned_roles_models_memberships_or_frequencies=0,
       production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),records))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","lewis"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.lewis)
