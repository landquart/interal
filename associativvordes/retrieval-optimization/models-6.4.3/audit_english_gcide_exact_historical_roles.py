"""Audit whether a printed ancient term is a donor rather than a comparison."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,re,tarfile
from audit_english_gcide_historical_cues import ARCH,ENT,ETY,TERMS,text,URL
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import latin
from verify_english_gcide_first_models import load

LAT=r"(?:LL[.]|L[.]|NL[.]|Lat[.])"
UNCERTAIN=re.compile(r"\b(?:perhaps|probably|uncertain|doubtful)\b",re.I)
COMPARISON=re.compile(r"(?:[.:;]\s*|^|\[\s*)(?:cf[.]|compare\b)",re.I)
def classify(t,word):
    n=latin(t)
    for m in re.finditer(r"\b"+LAT.lower()+r"\s+(?:[a-z]+\s*,\s*)?"+re.escape(latin(word))+r"(?![a-z])",n):
        before=n[:m.start()]
        c=list(COMPARISON.finditer(before))
        # A separately named 'from Latin' resets a preceding comparison
        # only if the comparative phrase is outside that derivation.
        if c and not re.search(r"(?:fr[.]|from)\s*$",before[c[-1].end():]):
            return "comparison_not_direct_Donor"
        if UNCERTAIN.search(before[-145:]):return "explicitly_uncertain_Donor"
        return "explicit_Latin_source_for_exact_reading"
    return "not_explicit_Latin_source_label"

def run(w,source):
    if digest(source)!=ARCH:raise ValueError("original dictionary archive changed")
    originals=load(w,"english-gcide-exact-historical-cues","output_sha256")
    intended=load(w,"english-gcide-supplementary-first-models","output_sha256")
    expected={r[2]:latin(r[6].split()[0]) for p in (w/"gcide-frozen-supplementary-paths.tsv").read_text().splitlines() if (r:=p.split("|"))}
    required={a["word"]:a for a in intended}
    if set(expected)!=set(required):raise ValueError("planned and verified head scopes disagree")
    by=defaultdict(dict)
    for a in originals:
        for b in a["historical_entries"]:
            if not b["formative_cue_terms"]:continue
            by[b["member"]][b["byte_offset"]]=(a,b)
    stats=Counter(); eligible=set(); res=[]
    with tarfile.open(source,"r|xz") as z:
        for s in z:
            if s.name not in by:continue
            payload=z.extractfile(s).read()
            for off,(a,q) in by[s.name].items():
                follow=ENT.search(payload,off+1)
                raw=payload[off:follow.start() if follow else len(payload)]
                evid=ETY.search(raw)
                if sha256(raw).hexdigest()!=q["archive_entry_sha256"] or not evid:raise ValueError("stored exact historical record changed")
                clause=text(evid[1]); proof=[]
                for h in q["formative_cue_terms"]:
                    role=classify(clause,h["term"]); stats[role]+=1
                    proof.append([h["term"],role,h["classical_locus"]])
                    exact=required.get(a["word"])
                    if exact and expected[a["word"]]==latin(h["term"]) and exact["gcide_entry"]==[s.name,off,q["archive_entry_sha256"]] and role=="explicit_Latin_source_for_exact_reading":
                        eligible.add(a["word"])
                res.append(dict(word=a["word"],source=URL,entry=[s.name,off,q["archive_entry_sha256"]],
                    article_POS=q["printed_POS"],label_role_terms=proof,
                    source_prose_redistributed=False,assigned_new_membership=False,assigned_model_by_screen=False))
    absent=sorted(set(required)-eligible)
    if absent:raise ValueError(("working scopes still lack explicit Latin bridge",absent))
    r=dict(exact_historical_entries_audited=len(res),retained_supplementary_documented_routes=len(eligible),
        documentary_role_census=dict(stats),matching_donor_is_not_whole_chain_confirmation=True,
        production_changed=False,output_sha256=dump(w/"english-gcide-donor-role-audit.jsonl.gz",res))
    (w/"english-gcide-donor-role-audit-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","source"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.source)
